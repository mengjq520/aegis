param(
    [Parameter(Mandatory=$true, Position=0)]
    [string]$Target,

    [switch]$DryRun,
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$Deploy = Join-Path $ScriptDir ".aegis\deploy.py"

$ArgsList = @($Deploy, $Target)
if ($DryRun) { $ArgsList += "--dry-run" }
if ($Force) { $ArgsList += "--force" }

python @ArgsList
