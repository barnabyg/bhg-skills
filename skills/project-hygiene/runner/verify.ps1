$ErrorActionPreference = 'Stop'
Push-Location $PSScriptRoot
try {
    python -m ruff format --check --no-cache .
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    python -m ruff check --no-cache .
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    python -m pyright --pythonpath (Get-Command python).Source .
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
    $flags = @()
    if ($env:CI) { $flags += '-x' }
    python -B -m pytest -p no:cacheprovider @flags
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
} finally { Pop-Location }
