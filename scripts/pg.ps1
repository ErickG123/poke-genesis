[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [ValidateSet('bootstrap', 'doctor', 'rom', 'rom-inspect', 'atlas', 'oracle', 'dataset', 'test')]
    [string]$Command = 'doctor',
    [Parameter(ValueFromRemainingArguments = $true)]
    [string[]]$CommandArgs
)

$ErrorActionPreference = 'Stop'
$repoRoot = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path
$python = Get-Command python -ErrorAction SilentlyContinue
if (-not $python) {
    $python = Get-Command py -ErrorAction SilentlyContinue
}
if (-not $python) {
    Write-Error 'Python 3.12+ was not found. Install a supported Python locally, then rerun this command.'
    exit 2
}

Push-Location $repoRoot
try {
    if ($python.Name -eq 'py.exe' -or $python.Name -eq 'py') {
        & $python.Source -3 scripts/pg.py $Command @CommandArgs
    } else {
        & $python.Source scripts/pg.py $Command @CommandArgs
    }
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
