# Crea due video sintetici in una cartella nuova. Richiede FFmpeg e una voce italiana.
param([string]$Destination)
$ErrorActionPreference = 'Stop'
if (!$Destination -or (Test-Path -LiteralPath $Destination)) {
    throw 'Indica una cartella di prova nuova.'
}
Add-Type -AssemblyName System.Speech
$voice = New-Object System.Speech.Synthesis.SpeechSynthesizer
try {
    $italian = $voice.GetInstalledVoices() | Where-Object {
        $_.Enabled -and $_.VoiceInfo.Culture.Name -eq 'it-IT'
    } | Select-Object -First 1
    if (!$italian) { throw 'Serve una voce italiana di Windows.' }
    $voice.SelectVoice($italian.VoiceInfo.Name)
    Write-Output $voice.Voice.Name
    $folder = (New-Item -ItemType Directory -Path $Destination).FullName
    $parts = @(
        'Oggi prepariamo una guida per organizzare i video sul computer. Apriamo la cartella delle registrazioni e scegliamo la ripresa migliore.'
        'Controlliamo adesso la traccia audio. Ascoltiamo la voce e verifichiamo il volume della registrazione.'
        'Iniziamo il montaggio. Eliminiamo le pause e gli errori e controlliamo il passaggio da una scena alla successiva.'
        'Passiamo alla copertina. Scegliamo un fotogramma nitido e aggiungiamo un titolo leggibile.'
        'Per concludere, esportiamo il video. Controlliamo il file finale e verifichiamo il titolo prima di pubblicare.'
    )
    for ($i = 0; $i -lt $parts.Count; $i++) {
        $voice.SetOutputToWaveFile((Join-Path $folder "$i.wav"))
        $voice.Speak($parts[$i])
        $voice.SetOutputToNull()
    }
    foreach ($minutes in 5,30) {
        $seconds = $minutes * 60
        $options = @('-nostdin','-v','error','-f','lavfi','-i',"testsrc2=s=960x540:r=2:d=$seconds")
        $filters = @()
        for ($i = 0; $i -lt $parts.Count; $i++) {
            $options += @('-i', (Join-Path $folder "$i.wav"))
            $delay = $i * $seconds * 200
            $filters += "[$($i+1):a]adelay=$($delay):all=1[a$i]"
        }
        $filters += "[a0][a1][a2][a3][a4]amix=inputs=5:normalize=0,apad=whole_dur=$seconds[a]"
        $output = Join-Path $folder "Prova $minutes minuti.mp4"
        & ffmpeg.exe @options -filter_complex ($filters -join ';') -map 0:v -map '[a]' -c:v libx264 -preset ultrafast -g 10 -c:a alac -ar 16000 -t $seconds $output
        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
        Get-FileHash -LiteralPath $output
    }
} finally {
    $voice.Dispose()
}
