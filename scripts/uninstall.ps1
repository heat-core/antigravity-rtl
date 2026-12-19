[CmdletBinding()]
param([Parameter(Mandatory=$true)][Alias('TargetWorkspace')][string]$Workspace, [switch]$DryRun)
$ErrorActionPreference = 'Stop'
$cli = Join-Path $PSScriptRoot 'rtl.py'
$argv = @($cli, 'restore', '--workspace', $Workspace)
if ($DryRun) { $argv += '--dry-run' }
if (Get-Command py -ErrorAction SilentlyContinue) { & py -3 @argv }
elseif (Get-Command python -ErrorAction SilentlyContinue) { & python @argv }
else { Write-Error 'Python 3 is required. No files were changed.' }
exit $LASTEXITCODE
