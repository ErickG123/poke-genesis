[CmdletBinding()]
param(
    [Parameter(Position = 0)]
    [ValidateSet('bootstrap', 'doctor', 'rom-inspect', 'test')]
    [string]$Command = 'doctor'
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
        & $python.Source -3 scripts/pg.py $Command
    } else {
        & $python.Source scripts/pg.py $Command
    }
    exit $LASTEXITCODE
}
finally {
    Pop-Location
}
