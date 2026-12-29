# Run from Windows PowerShell or PowerShell 7.
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

function Invoke-CheckedCommand {
    param([string]$Program, [string[]]$Arguments)
    & $Program @Arguments
    if ($LASTEXITCODE -ne 0) {
        throw "$Program failed (exit $LASTEXITCODE). Review the preceding error, correct it and rerun setup.ps1."
    }
}
if (-not [Environment]::Is64BitOperatingSystem) { throw 'Install 64-bit Windows and Python 3.11 x64.' }
if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
    throw 'Install Python 3.11 x64 with the Python launcher from python.org. Reopen PowerShell.'
}
if (-not (Get-Command ollama -ErrorAction SilentlyContinue)) {
    throw 'Install Ollama for Windows from https://ollama.com/download/windows and open a new PowerShell window.'
}
Invoke-CheckedCommand 'py' @('-3.11','-c','import sys; assert sys.maxsize > 2**32 and sys.version_info[:2]==(3,11)')
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path $python)) {
    Invoke-CheckedCommand 'py' @('-3.11','-m','venv','.venv')
}
Invoke-CheckedCommand $python @('-c','import sys; assert sys.version_info[:2]==(3,11)')
Invoke-CheckedCommand $python @('-m','pip','install','--upgrade','pip')
Invoke-CheckedCommand $python @('-m','pip','install','--only-binary=:all:','-r','requirements-windows.txt')
Invoke-CheckedCommand $python @('-m','pip','install','https://github.com/explosion/spacy-models/releases/download/en_core_web_sm-3.8.0/en_core_web_sm-3.8.0-py3-none-any.whl')
Invoke-CheckedCommand $python @('-m','pip','check')
Invoke-CheckedCommand $python @('prepare.py')
try {
    $null = Invoke-RestMethod -Method Get -Uri 'http://127.0.0.1:11434/api/version' -TimeoutSec 5
} catch {
    throw 'Open Ollama from Start or run ollama serve in another terminal. Rerun setup.ps1 when it is ready.'
}
Invoke-CheckedCommand 'ollama' @('pull','qwen2.5:1.5b')
Invoke-CheckedCommand $python @('doctor.py')
Write-Host 'Setup complete. Start the app with .\run.ps1'
