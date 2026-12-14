param([string]$Selection)
. "$PSScriptRoot\windows.ps1"

if ($Selection -notin 'whisper','ollama','all','serve' -or $args.Count) {
    [Console]::Error.WriteLine('Uso: models.ps1 whisper | ollama | all | serve')
    exit 2
}

function Install-StudioWhisper {
    $target = Get-StudioModel
    $hash = '1be3a9b2063867b937e64e2ec7483364a79917e157fa98c5d94b5c1fffea987b'
    if (Test-Path -LiteralPath $target) {
        if ((Get-FileHash -LiteralPath $target).Hash -ne $hash) {
            throw "File Whisper diverso da quello previsto. Conservato in $target"
        }
    } else {
        [IO.Directory]::CreateDirectory((Split-Path -Parent $target)) | Out-Null
        $partial = "$target.part"
        if (!(Test-Path -LiteralPath $partial) -or (Get-FileHash -LiteralPath $partial).Hash -ne $hash) {
            Write-Output 'Download Whisper Small multilingue (466 MiB).'
            & curl.exe --fail --location --proto '=https' --retry 2 -C - -o $partial 'https://huggingface.co/ggerganov/whisper.cpp/resolve/main/ggml-small.bin'
            if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        }
        if ((Get-FileHash -LiteralPath $partial).Hash -ne $hash) {
            [IO.File]::Move($partial, "$partial.invalid.$PID")
            throw 'Checksum Whisper non valido. File isolato.'
        }
        [IO.File]::Move($partial, $target)
    }
    Write-Output "Whisper Small verificato - $target"
}

function Get-StudioDigest {
    $client = New-Object System.Net.WebClient
    $client.Proxy = $null
    try {
        $data = $client.DownloadString('http://127.0.0.1:11434/api/tags') | ConvertFrom-Json
        foreach ($model in $data.models) {
            if ($model.name -eq 'qwen3:4b') { return $model.digest }
        }
    } catch {
        throw 'Avvia prima models.ps1 serve in un altro terminale.'
    } finally {
        $client.Dispose()
    }
}

if ($Selection -in 'whisper','all') { Install-StudioWhisper }
if ($Selection -eq 'whisper') { exit 0 }
$original = $env:PATH
$hostBefore = $env:OLLAMA_HOST
$cloudBefore = $env:OLLAMA_NO_CLOUD
$modelsBefore = $env:OLLAMA_MODELS
try {
    $env:PATH = Get-StudioPath
    $env:OLLAMA_HOST = '127.0.0.1:11434'
    $env:OLLAMA_NO_CLOUD = '1'
    $localModels = Join-Path $ToolsCache 'ollama-models'
    if (!$env:OLLAMA_MODELS -and (Test-Path -LiteralPath $localModels -PathType Container)) {
        $env:OLLAMA_MODELS = $localModels
    }
    if ($Selection -eq 'serve') {
        & ollama.exe serve
        exit $LASTEXITCODE
    }
    $digest = Get-StudioDigest
    if (!$digest) {
        Write-Output 'Download Qwen3 4B (circa 2,5 GB).'
        & ollama.exe pull qwen3:4b
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        $digest = Get-StudioDigest
    }
    if ($digest -ne '359d7dd4bcdab3d86b87d73ac27966f4dbb9f5efdfcc75d34a8764a09474fae7') {
        throw "Manifest Qwen3 diverso dalla versione provata. Digest locale: $digest"
    }
    Write-Output 'Qwen3 4B verificato.'
} finally {
    $env:PATH = $original
    $env:OLLAMA_HOST = $hostBefore
    $env:OLLAMA_NO_CLOUD = $cloudBefore
    $env:OLLAMA_MODELS = $modelsBefore
}
