<#
  Loads Duo Stars in an isolated Factorio instance and checks for errors.

  The test uses its own config, mods folder and write folder under
  %LOCALAPPDATA%\duo-stars-test, so it never touches your own settings,
  mod list or saves. Close Factorio before running it.

  1. Dumps the prototype data (data-raw-dump.json) to check the data stage.
  2. Creates a new map to check the control stage (on_init).
  3. Runs that map for 600 ticks to exercise the periodic scripts.
  Player-driven features (GUIs, roles) still need a real game to test.

  Usage: powershell -ExecutionPolicy Bypass -File tools\test-load.ps1
#>
param(
  [string]$FactorioExe = "C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe"
)

$ErrorActionPreference = "Stop"

$repo = Split-Path -Parent $PSScriptRoot
$testRoot = Join-Path $env:LOCALAPPDATA "duo-stars-test"
$modsDir = Join-Path $testRoot "mods"
$writeDir = Join-Path $testRoot "write-data"
$configPath = Join-Path $testRoot "config.ini"
$logPath = Join-Path $writeDir "factorio-current.log"

New-Item -ItemType Directory -Force $modsDir, $writeDir | Out-Null

# Link the repository into the test mods folder (a junction needs no admin rights).
$link = Join-Path $modsDir "duo-stars"
if (-not (Test-Path $link)) {
  New-Item -ItemType Junction -Path $link -Target $repo | Out-Null
}

@"
[path]
read-data=__PATH__executable__/../../data
write-data=$($writeDir -replace '\\', '/')
"@ | Set-Content -Encoding ascii $configPath

$modList = @{ mods = @(
  @{ name = "base"; enabled = $true },
  @{ name = "elevated-rails"; enabled = $true },
  @{ name = "quality"; enabled = $true },
  @{ name = "recycler"; enabled = $true },
  @{ name = "space-age"; enabled = $true },
  @{ name = "duo-stars"; enabled = $true }
) }
$modList | ConvertTo-Json -Depth 3 | Set-Content -Encoding ascii (Join-Path $modsDir "mod-list.json")

function Invoke-Factorio([string[]]$FactorioArgs, [string]$Step) {
  $allArgs = @("--config", "`"$configPath`"", "--mod-directory", "`"$modsDir`"") + $FactorioArgs
  $process = Start-Process -FilePath $FactorioExe -ArgumentList $allArgs -Wait -PassThru -WindowStyle Hidden
  $errors = Select-String -Path $logPath -Pattern "Error|Failed to load mods" -ErrorAction SilentlyContinue
  if ($process.ExitCode -ne 0 -or $errors) {
    Write-Host "FAILED: $Step (exit code $($process.ExitCode))" -ForegroundColor Red
    $errors | ForEach-Object { Write-Host $_.Line }
    Write-Host "Full log: $logPath"
    exit 1
  }
  Write-Host "OK: $Step" -ForegroundColor Green
}

Invoke-Factorio @("--dump-data") "data stage (dump-data)"
$map = Join-Path $testRoot "test-map.zip"
Invoke-Factorio @("--create", "`"$map`"") "control stage (new map)"
Invoke-Factorio @("--benchmark", "`"$map`"", "--benchmark-ticks", "600", "--disable-audio") "runtime (600 ticks)"

Write-Host "Prototype dump: $(Join-Path $writeDir 'script-output\data-raw-dump.json')"
