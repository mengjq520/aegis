$ErrorActionPreference = "Stop"

$CrgVersion = "2.4.0"
$PythonVersion = "3.12"

function Write-Info([string]$Message) {
    Write-Host "[Aegis CRG] $Message"
}

$uvxCommand = Get-Command uvx -ErrorAction SilentlyContinue
if (-not $uvxCommand) {
    Write-Info "uv/uvx not found; installing uv with the official Astral installer..."
    $installer = Invoke-RestMethod "https://astral.sh/uv/install.ps1"
    Invoke-Expression $installer

    $candidatePaths = @(
        (Join-Path $HOME ".local\bin\uvx.exe"),
        (Join-Path $HOME ".cargo\bin\uvx.exe")
    )
    $uvxPath = $candidatePaths | Where-Object { Test-Path $_ } | Select-Object -First 1
    if (-not $uvxPath) {
        throw "uvx was installed but could not be found. Open a new PowerShell window and rerun this script."
    }
} else {
    $uvxPath = $uvxCommand.Source
}

Write-Info "Preparing code-review-graph $CrgVersion with Python $PythonVersion..."
& $uvxPath --python $PythonVersion "code-review-graph@$CrgVersion" --version
if ($LASTEXITCODE -ne 0) {
    throw "CRG bootstrap failed with exit code $LASTEXITCODE."
}

Write-Info "Done. CRG is cached and ready for Claude Code."
Write-Info "Restart Claude Code from the Aegis repository root, then run /mcp."
