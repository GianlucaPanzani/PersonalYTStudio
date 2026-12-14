param([string]$Python, [switch]$Dev)
. "$PSScriptRoot\windows.ps1"

$venv = Join-Path $Project '.venv'
if (!(Test-Path -LiteralPath $venv)) {
    $base = Find-StudioPython $Python
    if (!$base) {
        [Console]::Error.WriteLine('Serve Python 3.12 x64. Indica python.exe con -Python.')
        exit 2
    }
    & $base -I -m venv $venv
    if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
}
Invoke-StudioPython -c 'import sys,struct; sys.exit(0 if sys.prefix!=sys.base_prefix and sys.version_info[:2]==(3,12) and struct.calcsize(''P'')==8 else 2)'
Invoke-StudioPython -m pip --disable-pip-version-check install --no-user --only-binary=:all: -r (Join-Path $PSScriptRoot 'requirements.lock')
$package = $Project
if ($Dev) { $package += '[dev]' }
Invoke-StudioPython -m pip --disable-pip-version-check install --no-user --no-build-isolation --only-binary=:all: -e $package
Invoke-StudioPython -m pip check
Invoke-StudioPython -m studio --version
Write-Output 'Installazione completata. Avvia con scripts\start.ps1 "E:\Video\YT".'
