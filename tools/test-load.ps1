<#
  Loads Duo Stars in an isolated Factorio instance and checks for errors.

  The test uses its own config, mods folder and write folder under
  %LOCALAPPDATA%\duo-stars-test, so it never touches your own settings,
  mod list or saves. Close Factorio before running it.

  1. Dumps the prototype data to check the data stage. A copy is saved as
     .test\data-raw-dump-<difficulty>.json for tools\cost-report.py.
  2. Creates a new map to check the control stage; the self-test mod
     (tools\selftest) checks the map and reports in the console.
  3. Runs that map for 600 ticks to exercise the periodic scripts.
  Player-driven features (GUIs, roles) still need a real game to test.

  Usage: powershell -ExecutionPolicy Bypass -File tools\test-load.ps1 [-Difficulty hard] [-FromZip]
#>
param(
  [ValidateSet("normal", "hard", "extreme")]
  [string]$Difficulty = "normal",
  [switch]$FromZip,
  [string]$FactorioExe = "C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe"
)

$ErrorActionPreference = "Stop"

$repo = Split-Path -Parent $PSScriptRoot
$testRoot = Join-Path $env:LOCALAPPDATA "duo-stars-test"
$modsDir = Join-Path $testRoot "mods"
$writeDir = Join-Path $testRoot "write-data"
$configPath = Join-Path $testRoot "config.ini"
$logPath = Join-Path $writeDir "factorio-current.log"

New-Item -ItemType Directory -Force $modsDir, $writeDir, (Join-Path $repo ".test") | Out-Null

# Link the repository into the test mods folder (a junction needs no admin
# rights), or with -FromZip use the package built by tools\package.ps1.
$link = Join-Path $modsDir "duo-stars"
Get-ChildItem $modsDir -Filter "duo-stars*_*.zip" | Remove-Item
if ($FromZip) {
  if (Test-Path $link) { (Get-Item $link).Delete() }
  # The duo-stars zip and its graphics packs (tools\package.ps1).
  $version = (Get-Content (Join-Path $repo "info.json") -Raw | ConvertFrom-Json).version
  $packs = Get-Content (Join-Path $PSScriptRoot "graphics-packs.json") -Raw | ConvertFrom-Json
  $zips = @("duo-stars_$version.zip") + ($packs.PSObject.Properties.Name | ForEach-Object { "${_}_$($packs.$_.version).zip" })
  foreach ($name in $zips) {
    $zip = Join-Path $repo "dist\$name"
    if (-not (Test-Path $zip)) { Write-Host "FAILED: no $name in dist\, run tools\package.ps1" -ForegroundColor Red; exit 1 }
    Copy-Item $zip $modsDir
  }
  Write-Host "Testing the packages: $($zips -join ', ')"
} else {
  # A test from another checkout (a worktree) points the junction at it.
  if ((Test-Path $link) -and ((Get-Item $link).Target -ne $repo)) { (Get-Item $link).Delete() }
  if (-not (Test-Path $link)) { New-Item -ItemType Junction -Path $link -Target $repo | Out-Null }
}
# Test-only helper mod with map checks (tools/selftest).
$selftestLink = Join-Path $modsDir "duo-stars-selftest"
if ((Test-Path $selftestLink) -and ((Get-Item $selftestLink).Target -ne (Join-Path $repo "tools\selftest"))) { (Get-Item $selftestLink).Delete() }
if (-not (Test-Path $selftestLink)) {
  New-Item -ItemType Junction -Path $selftestLink -Target (Join-Path $repo "tools\selftest") | Out-Null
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
  @{ name = "duo-stars"; enabled = $true },
  @{ name = "duo-stars-selftest"; enabled = $true }
) }
$modList | ConvertTo-Json -Depth 3 | Set-Content -Encoding ascii (Join-Path $modsDir "mod-list.json")

# mod-settings.dat is a binary "property tree". Only the difficulty (a string
# setting) is written; every other setting keeps its default value.
function Write-ModSettings([string]$Path, [hashtable]$StartupStrings) {
  $bytes = New-Object System.Collections.Generic.List[byte]
  function Add-UInt16([int]$v) { $bytes.AddRange([BitConverter]::GetBytes([uint16]$v)) }
  function Add-UInt32([int]$v) { $bytes.AddRange([BitConverter]::GetBytes([uint32]$v)) }
  function Add-String([string]$s) {
    if ($s -eq "") { $bytes.Add(1); return }
    $data = [Text.Encoding]::UTF8.GetBytes($s)
    $bytes.Add(0)
    if ($data.Length -lt 255) { $bytes.Add([byte]$data.Length) } else { $bytes.Add(255); Add-UInt32 $data.Length }
    $bytes.AddRange($data)
  }
  function Add-Dictionary([int]$count) { $bytes.Add(5); $bytes.Add(0); Add-UInt32 $count }

  2, 1, 24, 0 | ForEach-Object { Add-UInt16 $_ }  # game version
  $bytes.Add(0)
  Add-Dictionary 3
  Add-String "startup"
  Add-Dictionary $StartupStrings.Count
  foreach ($name in $StartupStrings.Keys) {
    Add-String $name
    Add-Dictionary 1
    Add-String "value"
    $bytes.Add(3); $bytes.Add(0); Add-String $StartupStrings[$name]
  }
  Add-String "runtime-global"; Add-Dictionary 0
  Add-String "runtime-per-user"; Add-Dictionary 0
  [IO.File]::WriteAllBytes($Path, $bytes.ToArray())
}

$settingsPath = Join-Path $modsDir "mod-settings.dat"
Remove-Item $settingsPath -ErrorAction SilentlyContinue
if ($Difficulty -ne "normal") {
  Write-ModSettings $settingsPath @{ "duo-stars-difficulty" = $Difficulty }
}
Write-Host "Difficulty: $Difficulty"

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
$dumpPath = Join-Path $repo ".test\data-raw-dump-$Difficulty.json"
Copy-Item (Join-Path $writeDir "script-output\data-raw-dump.json") $dumpPath -Force

# Headless runs do not load sprites: check that every mod file the
# prototypes point to exists (tier paint is made by tools\make-graphics.py).
$missing = Select-String -Path $dumpPath -Pattern '__duo-stars__/([^"]+)' -AllMatches |
  ForEach-Object { $_.Matches } | ForEach-Object { $_.Groups[1].Value } | Sort-Object -Unique |
  Where-Object { -not (Test-Path (Join-Path $repo $_)) }
if ($missing) {
  Write-Host "FAILED: $(@($missing).Count) graphics files missing (run python tools\make-graphics.py --only tiers), first: $(@($missing)[0])" -ForegroundColor Red
  exit 1
}
Write-Host "OK: every mod file exists" -ForegroundColor Green

# The dump runs without graphics: a sheet of another size would only stop the real game.
python (Join-Path $repo "tools\check-sprite-sizes.py") $dumpPath
if ($LASTEXITCODE -ne 0) {
  Write-Host "FAILED: sprites larger than their picture" -ForegroundColor Red
  exit 1
}

# Recipes and belts show the same pictures of the items as their icons.
python (Join-Path $repo "tools\check-recipe-icons.py") $dumpPath
if ($LASTEXITCODE -ne 0) {
  Write-Host "FAILED: recipes or belts with a picture their items no longer show" -ForegroundColor Red
  exit 1
}

# Every research within reach, every recipe given by one.
python (Join-Path $repo "tools\check-research.py") $dumpPath
if ($LASTEXITCODE -ne 0) {
  Write-Host "FAILED: researches out of reach or recipes nobody gives" -ForegroundColor Red
  exit 1
}

$map = Join-Path $testRoot "test-map.zip"
$selftestReport = Join-Path $writeDir "script-output\duo-stars-selftest.txt"
Remove-Item $selftestReport -ErrorAction SilentlyContinue
Invoke-Factorio @("--create", "`"$map`"", "--map-gen-seed", "123456") "control stage (new map)"

$report = Get-Content $selftestReport -ErrorAction SilentlyContinue
if (-not $report) { Write-Host "FAILED: self-test report missing" -ForegroundColor Red; exit 1 }
$report | ForEach-Object { Write-Host "  $_" }
if ($report | Where-Object { $_ -like "FAIL*" }) { Write-Host "FAILED: self-test" -ForegroundColor Red; exit 1 }

$runtimeReport = Join-Path $writeDir "script-output\duo-stars-selftest-runtime.txt"
Remove-Item $runtimeReport -ErrorAction SilentlyContinue
Invoke-Factorio @("--benchmark", "`"$map`"", "--benchmark-ticks", "600", "--disable-audio") "runtime (600 ticks)"

$report = Get-Content $runtimeReport -ErrorAction SilentlyContinue
if (-not $report) { Write-Host "FAILED: runtime self-test report missing" -ForegroundColor Red; exit 1 }
$report | ForEach-Object { Write-Host "  $_" }
if ($report | Where-Object { $_ -like "FAIL*" }) { Write-Host "FAILED: runtime self-test" -ForegroundColor Red; exit 1 }
