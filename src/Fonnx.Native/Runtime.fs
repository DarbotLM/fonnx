namespace Fonnx.Native

open System
open System.Diagnostics
open System.IO
open System.Text.Json
open Google.Protobuf
open Microsoft.ML.OnnxRuntime
open Vortice.DXGI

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
            // ORT DML uses EnumAdapters order, not high-performance preference order.
            use factory = DXGI.CreateDXGIFactory1<IDXGIFactory1>()
            let mutable selected = Unchecked.defaultof<IDXGIAdapter>
            if factory.EnumAdapters(uint32 device, &selected).Failure then
                invalidArg "device" $"DXGI adapter {device} is unavailable."
            use gpu = selected
            let description = gpu.Description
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
