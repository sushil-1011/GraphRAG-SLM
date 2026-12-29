$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
foreach ($file in @($python,'storage\minilm\model.safetensors','storage\qwen.json','data\hotpotqa\validation.parquet')) {
    if (-not (Test-Path $file)) { throw "Missing $file. Run .\setup.ps1 first." }
}
$env:OMP_NUM_THREADS = '2'
$env:MKL_NUM_THREADS = '2'
$env:HF_HUB_OFFLINE = '1'
$env:HF_DATASETS_OFFLINE = '1'
$env:TOKENIZERS_PARALLELISM = 'false'
& $python -m streamlit run app.py --server.address 127.0.0.1 --server.port 8501 --browser.serverAddress localhost
if ($LASTEXITCODE -ne 0) { throw 'Launch failed. Check that port 8501 is free and rerun setup.ps1 if imports failed.' }
