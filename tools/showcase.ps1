<#
  Takes the in-game pictures of the mod portal page.

  Uses its own Factorio instance under %LOCALAPPDATA%\duo-stars-showcase
  (config, mods, saves), with the helper mod tools\showcase: it builds the
  scenes on a new map, then Factorio opens that map with graphics and the
  helper takes the pictures, then the frames of the trailer. They are copied to
  tools\build\showcase\ (frames in video\, see tools\make-trailer.py).
  Close Factorio first. Run it from a normal terminal: the game window must
  open on the desktop.

  Usage: powershell -ExecutionPolicy Bypass -File tools\showcase.ps1
#>
param(
  [string]$FactorioExe = "C:\Program Files (x86)\Steam\steamapps\common\Factorio\bin\x64\factorio.exe",
  [int]$TimeoutSeconds = 900
)
$ErrorActionPreference = "Stop"
$repo = Split-Path -Parent $PSScriptRoot
$root = Join-Path $env:LOCALAPPDATA "duo-stars-showcase"
$modsDir = Join-Path $root "mods"
$writeDir = Join-Path $root "write-data"
$configPath = Join-Path $root "config.ini"
$output = Join-Path $writeDir "script-output\showcase"
New-Item -ItemType Directory -Force $modsDir, $writeDir | Out-Null

foreach ($mod in @(@("duo-stars", $repo), @("duo-stars-showcase", (Join-Path $repo "tools\showcase")))) {
  $link = Join-Path $modsDir $mod[0]
  if ((Test-Path $link) -and ((Get-Item $link).Target -ne $mod[1])) { (Get-Item $link).Delete() }
  if (-not (Test-Path $link)) { New-Item -ItemType Junction -Path $link -Target $mod[1] | Out-Null }
}

@"
[path]
read-data=__PATH__executable__/../../data
write-data=$($writeDir -replace '\\', '/')
[graphics]
full-screen=false
"@ | Set-Content -Encoding ascii $configPath

$names = "base", "elevated-rails", "quality", "recycler", "space-age", "duo-stars", "duo-stars-showcase"
@{ mods = @($names | ForEach-Object { @{ name = $_; enabled = $true } }) } |
  ConvertTo-Json -Depth 3 | Set-Content -Encoding ascii (Join-Path $modsDir "mod-list.json")

function Start-Factorio([string[]]$FactorioArgs, [switch]$Wait) {
  $allArgs = @("--config", "`"$configPath`"", "--mod-directory", "`"$modsDir`"") + $FactorioArgs
  if ($Wait) { return Start-Process -FilePath $FactorioExe -ArgumentList $allArgs -Wait -PassThru -WindowStyle Hidden }
  return Start-Process -FilePath $FactorioExe -ArgumentList $allArgs -PassThru
}

# 1. A new map: the helper builds the scenes in on_init.
$map = Join-Path $root "showcase-map.zip"
Remove-Item $map -ErrorAction SilentlyContinue
$created = Start-Factorio @("--create", "`"$map`"", "--map-gen-seed", "123456") -Wait
if ($created.ExitCode -ne 0 -or -not (Test-Path $map)) {
  Write-Host "FAILED: map creation, see $(Join-Path $writeDir 'factorio-current.log')" -ForegroundColor Red
  exit 1
}
Select-String -Path (Join-Path $writeDir "factorio-current.log") -Pattern "showcase .* failed" | ForEach-Object { Write-Host $_.Line -ForegroundColor Yellow }

# 2. Open it with graphics; the helper writes done.txt after the pictures.
Remove-Item $output -Recurse -ErrorAction SilentlyContinue
$process = Start-Factorio @("--load-game", "`"$map`"", "--disable-audio")
$done = Join-Path $output "done.txt"
$deadline = (Get-Date).AddSeconds($TimeoutSeconds)
while ((Get-Date) -lt $deadline -and -not (Test-Path $done)) { Start-Sleep -Seconds 2 }
Start-Sleep -Seconds 5  # screenshots are written after the tick that asked for them
# Steam may restart the game in a new process: stop every instance of this folder.
Stop-Process -Id $process.Id -Force -ErrorAction SilentlyContinue
Get-CimInstance Win32_Process -Filter "Name = 'factorio.exe'" |
  Where-Object { $_.CommandLine -like "*duo-stars-showcase*" } |
  ForEach-Object { Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue }

$target = Join-Path $repo "tools\build\showcase"
New-Item -ItemType Directory -Force $target | Out-Null
Get-ChildItem $target -Filter "*.png" | Remove-Item
$pictures = @(Get-ChildItem $output -Filter "*.png" -ErrorAction SilentlyContinue)
$pictures | Copy-Item -Destination $target -Force
# The frames of the trailer (tools/make-trailer.py).
$videoTarget = Join-Path $target "video"
Remove-Item $videoTarget -Recurse -ErrorAction SilentlyContinue
if (Test-Path (Join-Path $output "video")) { Copy-Item (Join-Path $output "video") $videoTarget -Recurse }
Write-Host "$($pictures.Count) pictures in $target (expected $(if (Test-Path $done) { Get-Content $done } else { '?' }))"
