namespace Fonnx.Native

open System
open System.Diagnostics
open System.IO
open System.Runtime.InteropServices
open System.Text.Json
open Google.Protobuf
open Microsoft.ML.OnnxRuntime
open Microsoft.ML.OnnxRuntime.Tensors

module private Dxgi =
    [<Struct; StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)>]
    type AdapterDesc =
        [<MarshalAs(UnmanagedType.ByValTStr, SizeConst = 128)>]
        val mutable Description: string
        val mutable VendorId: uint32
        val mutable DeviceId: uint32
        val mutable SubSysId: uint32
        val mutable Revision: uint32
        val mutable DedicatedVideoMemory: unativeint
        val mutable DedicatedSystemMemory: unativeint
        val mutable SharedSystemMemory: unativeint
        val mutable LuidLow: uint32
        val mutable LuidHigh: int32

    [<DllImport("dxgi.dll", ExactSpelling = true); DefaultDllImportSearchPaths(DllImportSearchPath.System32)>]
    extern int CreateDXGIFactory1(Guid& iid, nativeint& factory)

    [<UnmanagedFunctionPointer(CallingConvention.StdCall)>]
    type EnumAdapters = delegate of nativeint * uint32 * byref<nativeint> -> int
    [<UnmanagedFunctionPointer(CallingConvention.StdCall)>]
    type GetDesc = delegate of nativeint * byref<AdapterDesc> -> int

    let private methodAt<'T when 'T :> Delegate> (instance: nativeint) slot =
        let table = Marshal.ReadIntPtr instance
        Marshal.GetDelegateForFunctionPointer<'T>(Marshal.ReadIntPtr(table, slot * IntPtr.Size))

    let describe index =
        if not (OperatingSystem.IsWindows()) then invalidOp "DirectML requires Windows DXGI."
        let mutable iid = Guid("770aae78-f26f-4dba-a829-253c83d1b387") // IDXGIFactory1
        let mutable factory, adapter = 0n, 0n
        Marshal.ThrowExceptionForHR(CreateDXGIFactory1(&iid, &factory))
        try
            // Both interfaces inherit the seven IUnknown/IDXGIObject methods.
            // ORT indexes IDXGIFactory::EnumAdapters, not GPU preference order.
            let hr = (methodAt<EnumAdapters> factory 7).Invoke(factory, uint32 index, &adapter)
            if uint32 hr = 0x887A0002u then invalidArg "device" $"DXGI adapter {index} is unavailable."
            Marshal.ThrowExceptionForHR hr
            try
                let mutable desc = Unchecked.defaultof<AdapterDesc>
                // IDXGIAdapter::GetDesc follows EnumOutputs.
                Marshal.ThrowExceptionForHR((methodAt<GetDesc> adapter 8).Invoke(adapter, &desc))
                desc
            finally Marshal.Release adapter |> ignore
        finally Marshal.Release factory |> ignore

type Placement =
    { RequestedProvider: string
      ActualExecutionProviders: string[]
      NodeExecutions: Collections.Generic.IDictionary<string,int>
      CpuFallbackOperations: int
      AdapterIndex: Nullable<int>
      GpuAdapter: string
      PeakVramBytes: Nullable<int64>
      ModelLoadMs: float
      ModelPrecision: string
      GraphAdaptations: string[]
      RuntimeVersion: string }

/// One profiled workload, possibly many graph runs. Finish before publishing audio.
type Runtime(modelPath: string, provider: string, device: int, allowCpuNodes: bool, profileDirectory: string, inspectSpeechGraph: bool) =
    static let profiles =
        use source = typeof<Runtime>.Assembly.GetManifestResourceStream("Fonnx.Native.profiles.windows.json")
        use document = JsonDocument.Parse(source)
        document.RootElement.Clone()
    let cpu = "CPUExecutionProvider"
    let dml = "DmlExecutionProvider"
    let requested =
        match provider.ToLowerInvariant() with
        | "cpu" | "cpuexecutionprovider" -> cpu
        | "directml" | "dml" | "dmlexecutionprovider" -> dml
        | profile ->
            let mutable item = Unchecked.defaultof<JsonElement>
            if not (profiles.GetProperty("profiles").TryGetProperty(profile, &item)) then
                invalidArg "provider" $"Unknown execution profile '{provider}'."
            let name = item.GetProperty("provider").GetString()
            if isNull name then invalidArg "provider" (item.GetProperty("reason").GetString())
            name
    let accelerator = requested = dml
    let adapter =
        if device < 0 || (not accelerator && device <> 0) then invalidArg "device" "Invalid adapter index."
        if not accelerator then null
        else
            let description = Dxgi.describe device
            if provider.Equals("amd-windows", StringComparison.OrdinalIgnoreCase) && description.VendorId <> 0x1002u then
                invalidArg "device" "The amd-windows profile requires an AMD DXGI adapter."
            description.Description
    let adaptations = ResizeArray<string>()
    let mutable precision = null
    let prefix = Path.Combine(Path.GetFullPath(profileDirectory), "fonnx-" + Guid.NewGuid().ToString("N"))
    let load = Stopwatch.StartNew()
    let session =
        if not (File.Exists modelPath) then raise (FileNotFoundException("ONNX model not found.", modelPath))
        Directory.CreateDirectory(profileDirectory) |> ignore
        use options = new SessionOptions()
        if accelerator then
            options.EnableMemoryPattern <- false
            options.ExecutionMode <- ExecutionMode.ORT_SEQUENTIAL
            options.AppendExecutionProvider_DML(device)
            if not allowCpuNodes then options.AddSessionConfigEntry("session.disable_cpu_ep_fallback", "1")
        else
            options.AppendExecutionProvider_CPU(1)
        options.ProfileOutputPathPrefix <- prefix
        options.EnableProfiling <- true
        try
            if inspectSpeechGraph then
                use stream = File.OpenRead modelPath
                if stream.Length > 1024L * 1024L * 1024L then invalidArg "modelPath" "Speech graph exceeds the 1 GiB inline model budget."
                let model = Onnx.ModelProto.Parser.ParseFrom(stream)
                let types =
                    model.Graph.Initializer
                    |> Seq.choose (fun tensor ->
                        match tensor.DataType with
                        | 1 -> Some "float32"
                        | 10 -> Some "float16"
                        | 16 -> Some "bfloat16"
                        | 2 when tensor.Dims.Count >= 2 -> Some "uint8"
                        | 3 when tensor.Dims.Count >= 2 -> Some "int8"
                        | _ -> None)
                    |> Seq.distinct |> Seq.sort |> String.concat "+"
                if types.Length > 0 then precision <- types
                for node in model.Graph.Node do
                    if accelerator && node.OpType = "ConvTranspose" && node.Domain = "" then
                        let attribute name = node.Attribute |> Seq.tryFind (fun a -> a.Name = name)
                        // The right crop is pads_end - output_padding. DML rejects some 1D
                        // exports with explicit output_padding even when that crop is nonnegative.
                        match attribute "pads", attribute "output_padding", attribute "output_shape", attribute "auto_pad" with
                        | Some pads, Some extra, None, None when pads.Ints.Count = 2 && extra.Ints.Count = 1 &&
                                                               extra.Ints[0] > 0L && extra.Ints[0] <= pads.Ints[1] ->
                            pads.Ints[1] <- pads.Ints[1] - extra.Ints[0]
                            node.Attribute.Remove(extra) |> ignore
                            adaptations.Add("fold-output-padding:" + node.Name)
                        | _ -> ()
                if model.Graph.Initializer |> Seq.exists (fun t -> t.ExternalData.Count > 0) then
                    invalidArg "modelPath" "This profile requires an inline speech graph."
                if adaptations.Count > 0 then new InferenceSession(model.ToByteArray(), options)
                else new InferenceSession(modelPath, options)
            else new InferenceSession(modelPath, options)
        with _ ->
            for path in Directory.EnumerateFiles(profileDirectory, Path.GetFileName(prefix) + "*.json") do File.Delete path
            reraise()
    let loadMs = load.Elapsed.TotalMilliseconds
    let mutable ended = false
    let mutable peak = Nullable<int64>()

    // Dedicated GPU memory is distinct from shared RAM on UMA hardware.
    let sample () =
        if accelerator then
            try
                let names = PerformanceCounterCategory("GPU Process Memory").GetInstanceNames()
                let pid = $"pid_{Environment.ProcessId}_"
                let own = names |> Array.filter (fun n -> n.StartsWith(pid, StringComparison.OrdinalIgnoreCase))
                if own.Length > 0 then
                    let bytes = own |> Array.sumBy (fun n ->
                        use counter = new PerformanceCounter("GPU Process Memory", "Dedicated Usage", n, true)
                        counter.RawValue)
                    lock session (fun () -> peak <- Nullable(max (peak.GetValueOrDefault()) bytes))
            with
            | :? InvalidOperationException | :? ComponentModel.Win32Exception | :? UnauthorizedAccessException
            | :? PlatformNotSupportedException | :? ArgumentException -> ()

    let sampler =
        if accelerator then new Threading.Timer((fun _ -> sample()), null, 0, 200)
        else null

    static member Profiles = profiles

    member _.Session =
        if ended then invalidOp "Profiling has already ended."
        session

    member _.Finish() =
        if ended then invalidOp "Profiling has already ended."
        ended <- true
        if not (isNull sampler) then sampler.DisposeAsync().AsTask().GetAwaiter().GetResult()
        sample()
        let path = session.EndProfiling()
        try
            use input = File.OpenRead path
            use profile = JsonDocument.Parse input
            let counts = Collections.Generic.Dictionary<string,int>()
            for evt in profile.RootElement.EnumerateArray() do
                if evt.GetProperty("cat").GetString() = "Node" then
                    let mutable value = Unchecked.defaultof<JsonElement>
                    if evt.GetProperty("args").TryGetProperty("provider", &value) then
                        let name = value.GetString()
                        if not (String.IsNullOrEmpty name) then
                            counts[name] <- (match counts.TryGetValue name with true, n -> n | _ -> 0) + 1
            if not (counts.ContainsKey requested) then
                raise (InvalidDataException $"No profiled graph execution on {requested}.")
            let fallback = if accelerator && counts.ContainsKey cpu then counts[cpu] else 0
            if not allowCpuNodes && fallback > 0 then raise (InvalidDataException "Unexpected CPU execution.")
            { RequestedProvider = requested
              ActualExecutionProviders = counts.Keys |> Seq.sort |> Array.ofSeq
              NodeExecutions = counts
              CpuFallbackOperations = fallback
              AdapterIndex = if accelerator then Nullable device else Nullable()
              GpuAdapter = adapter
              PeakVramBytes = lock session (fun () -> peak)
              ModelLoadMs = loadMs
              ModelPrecision = precision
              GraphAdaptations = adaptations.ToArray()
              RuntimeVersion = OrtEnv.Instance().GetVersionString() }
        finally
            File.Delete path

    interface IDisposable with
        member _.Dispose() =
            if not ended && not (isNull sampler) then sampler.DisposeAsync().AsTask().GetAwaiter().GetResult()
            try
                if not ended then
                    ended <- true
                    File.Delete(session.EndProfiling())
            finally session.Dispose()

/// A reusable single-utterance graph binding. The caller owns the profiled Runtime.
type SpeechGraph(session: InferenceSession, vocabularyPath: string) =
    let inputs, outputs = session.InputMetadata, session.OutputMetadata
    let tokenName =
        if inputs.ContainsKey "input_ids" then "input_ids"
        elif inputs.ContainsKey "tokens" then "tokens"
        else invalidArg "session" "Expected input_ids or tokens."
    let waveform =
        if outputs.ContainsKey "waveform" then "waveform"
        elif outputs.ContainsKey "audio" then "audio"
        elif outputs.Count = 1 then Seq.head outputs.Keys
        else invalidArg "session" "Ambiguous waveform output."
    let timed = outputs.ContainsKey "duration"
    let vocabulary =
        let config =
            if not (String.IsNullOrWhiteSpace vocabularyPath) then File.ReadAllText vocabularyPath
            else
                let configs =
                    session.ModelMetadata.CustomMetadataMap
                    |> Seq.choose (fun pair ->
                        if pair.Key.EndsWith("_config", StringComparison.Ordinal) || pair.Key = "config" then
                            use doc = JsonDocument.Parse pair.Value
                            let mutable vocab = Unchecked.defaultof<JsonElement>
                            if doc.RootElement.ValueKind = JsonValueKind.Object &&
                               doc.RootElement.TryGetProperty("vocab", &vocab) then Some pair.Value else None
                        else None)
                    |> Seq.toArray
                match configs with
                | [| value |] -> value
                | _ -> invalidArg "vocabularyPath" "No unique embedded vocabulary. Supply an explicit configuration."
        use doc = JsonDocument.Parse config
        let result = Collections.Generic.Dictionary<char,int64>()
        for item in doc.RootElement.GetProperty("vocab").EnumerateObject() do
            let value = item.Value.GetInt64()
            if item.Name.Length <> 1 || value < 0L then invalidArg "vocabularyPath" $"Invalid token {item.Name}."
            result.Add(item.Name[0], value)
        result
    let tokenType = inputs[tokenName].ElementType
    let speedType =
        if inputs.Count <> 3 || not (inputs.ContainsKey "speed" && inputs.ContainsKey "style") then
            invalidArg "session" "Expected token, style and speed inputs."
        inputs["speed"].ElementType
    let speedValue speed =
        if not (speed >= 0.5f && speed <= 2.f) then invalidArg "speed" "Expected speed in [0.5,2]."
        if speedType = typeof<int> || speedType = typeof<int64> then max 1.f (MathF.Round speed)
        else speed

    static member private Tensor(name, data: 'T[], shape: int[]) =
        NamedOnnxValue.CreateFromTensor(name, DenseTensor<'T>(Memory<'T>(data), ReadOnlySpan<int>(shape)))

    member _.HasDurations = timed
    member _.Contains(symbol: char) = vocabulary.ContainsKey symbol
    member _.EffectiveSpeed(speed: single) = speedValue speed

    member _.Run(phonemes: string, style: single[], speed: single) =
        if String.IsNullOrEmpty phonemes || phonemes.Length > 510 then invalidArg "phonemes" "Expected 1..510 symbols."
        if style.Length <> 256 || not (Array.forall Single.IsFinite style) then invalidArg "style" "Expected 256 finite style values."
        let padded = Array.zeroCreate<int64> (phonemes.Length + 2)
        for i = 0 to phonemes.Length-1 do padded[i+1] <- vocabulary[phonemes[i]]
        let shape = [|1; padded.Length|]
        let tokens =
            if tokenType = typeof<int64> then SpeechGraph.Tensor(tokenName, padded, shape)
            elif tokenType = typeof<int> then SpeechGraph.Tensor(tokenName, Array.map Checked.int padded, shape)
            else invalidArg "session" $"Unsupported token type: {tokenType}"
        let value = speedValue speed
        let rate =
            if speedType = typeof<single> then SpeechGraph.Tensor("speed", [|value|], [|1|])
            elif speedType = typeof<double> then SpeechGraph.Tensor("speed", [|float value|], [|1|])
            elif speedType = typeof<int> then SpeechGraph.Tensor("speed", [|int value|], [|1|])
            elif speedType = typeof<int64> then SpeechGraph.Tensor("speed", [|int64 value|], [|1|])
            else invalidArg "session" $"Unsupported speed type: {speedType}"
        let conditioning = SpeechGraph.Tensor("style", style, [|1;256|])
        use results = session.Run([| tokens; conditioning; rate |])
        let output name = results |> Seq.find (fun item -> item.Name = name)
        let samples = (output waveform).AsTensor<single>().ToDenseTensor().Buffer.ToArray()
        if samples.Length = 0 || not (Array.forall Single.IsFinite samples) then
            raise (InvalidDataException "Empty or non-finite waveform.")
        let edges =
            if not timed then [||]
            else
                let durations = (output "duration").AsTensor<int64>().ToDenseTensor().Buffer.ToArray()
                if durations.Length <> padded.Length ||
                   Array.exists (fun n -> n < 0L || n > int64 samples.Length) durations then
                    raise (InvalidDataException "Expected nonnegative durations including both padding tokens.")
                let total = Array.sum durations
                if total <= 0L then raise (InvalidDataException "Empty duration output.")
                let mutable frames = 0L
                Array.init (phonemes.Length+1) (fun i ->
                    frames <- frames + durations[i]
                    int (Math.Round(float frames * float samples.Length / float total)))
        samples, edges
