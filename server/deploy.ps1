<#
  Deploys the Duo Stars dedicated server to the VPS (Docker, /opt/docker/factorio).

  1. Builds the zips of Duo Stars and Waxo & Magneta (tools\package.ps1 of each repo).
  2. Uploads compose.yml, the server config, mod-list.json and the mod zips.
  3. Restarts the container (players are kicked; the server saves before stopping).

  Settings live in server\.env (ignored by git), created on the first run with a
  random game password. Players get the mods from the mod portal when they
  join: publish the same versions there.

  Usage: powershell -ExecutionPolicy Bypass -File server\deploy.ps1 [-NoRestart] [-VpsHost user@host]
#>
param(
  [string]$VpsHost = "",
  [string]$RemoteDir = "/opt/docker/factorio",
  [switch]$NoRestart
)
$ErrorActionPreference = "Stop"

$serverDir = $PSScriptRoot
$duoRepo = Split-Path -Parent $serverDir
$waxRepo = Join-Path (Split-Path -Parent $duoRepo) "wax-o"
$envPath = Join-Path $serverDir ".env"

# --- Settings -----------------------------------------------------------------
if (-not (Test-Path $envPath)) {
  $chars = "abcdefghijkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ23456789".ToCharArray()
  $password = -join (1..16 | ForEach-Object { $chars | Get-Random })
  @(
    "# Factorio version of the server: must match the players' game exactly.",
    "FACTORIO_VERSION=2.1.25",
    "# Password asked when joining.",
    "GAME_PASSWORD=$password",
    "# Factorio usernames of the server admins, comma separated.",
    "ADMINS=",
    "# SSH target of the VPS (user@host).",
    "VPS_HOST="
  ) | Set-Content -Encoding ASCII $envPath
  Write-Host "Created server\.env (game password generated there)" -ForegroundColor Yellow
}
$settings = @{}
Get-Content $envPath | Where-Object { $_ -match "^\s*([A-Z_]+)=(.*)$" } | ForEach-Object {
  $settings[$Matches[1]] = $Matches[2].Trim()
}
foreach ($key in @("FACTORIO_VERSION", "GAME_PASSWORD")) {
  if (-not $settings[$key]) { throw "$key is empty in server\.env" }
}
if (-not $VpsHost) { $VpsHost = $settings["VPS_HOST"] }
if (-not $VpsHost) { throw "VPS_HOST is empty in server\.env (user@host of the VPS)" }
if ($settings["GAME_PASSWORD"] -notmatch '^[A-Za-z0-9_\-]+$') {
  throw "GAME_PASSWORD may only use letters, digits, - and _"
}

# --- Mod zips ------------------------------------------------------------------
# Same zips as on the mod portal (Duo Stars ships as several mods: the code and
# its graphics packs). Upload the same version to the portal before playing:
# players download the mods from there when they join.
$zips = @()
foreach ($repo in @($duoRepo, $waxRepo)) {
  & powershell -NoProfile -ExecutionPolicy Bypass -File (Join-Path $repo "tools\package.ps1")
  if ($LASTEXITCODE -ne 0) { throw "Packaging failed in $repo" }
  $info = Get-Content (Join-Path $repo "info.json") -Raw | ConvertFrom-Json
  $zips += Join-Path $repo "dist\$($info.name)_$($info.version).zip"
  $packsPath = Join-Path $repo "tools\graphics-packs.json"
  if (Test-Path $packsPath) {
    $packs = Get-Content $packsPath -Raw | ConvertFrom-Json
    foreach ($pack in $packs.PSObject.Properties.Name) { $zips += Join-Path $repo "dist\${pack}_$($packs.$pack.version).zip" }
  }
}

# --- Staging folder ------------------------------------------------------------
$stage = Join-Path $env:TEMP "duo-factorio-deploy"
Remove-Item $stage -Recurse -Force -ErrorAction SilentlyContinue
New-Item -ItemType Directory -Force "$stage\config", "$stage\mods" | Out-Null

$utf8 = New-Object System.Text.UTF8Encoding($false)
function Write-Lf([string]$path, [string]$text) {
  [System.IO.File]::WriteAllText($path, $text.Replace("`r`n", "`n"), $utf8)
}

Write-Lf "$stage\compose.yml" (Get-Content "$serverDir\compose.yml" -Raw)
Write-Lf "$stage\.env" "FACTORIO_VERSION=$($settings['FACTORIO_VERSION'])`n"
$serverSettings = (Get-Content "$serverDir\config\server-settings.json" -Raw).Replace("__GAME_PASSWORD__", $settings["GAME_PASSWORD"])
Write-Lf "$stage\config\server-settings.json" $serverSettings
$admins = @(($settings["ADMINS"] -split ",") | ForEach-Object { $_.Trim() } | Where-Object { $_ })
Write-Lf "$stage\config\server-adminlist.json" (ConvertTo-Json -InputObject $admins)
Write-Lf "$stage\mods\mod-list.json" (Get-Content "$serverDir\config\mod-list.json" -Raw)
# Optional: startup settings of the mods (copy of a game's mods\mod-settings.dat).
if (Test-Path "$serverDir\config\mod-settings.dat") {
  Copy-Item "$serverDir\config\mod-settings.dat" "$stage\mods\"
}
foreach ($zip in $zips) { Copy-Item $zip "$stage\mods\" }

# --- Upload and restart ---------------------------------------------------------
$tmp = "/tmp/duo-factorio-deploy"
ssh $VpsHost "rm -rf $tmp"
scp -r -q $stage "${VpsHost}:$tmp"
if ($LASTEXITCODE -ne 0) { throw "Upload failed" }

$restart = if ($NoRestart) { "echo 'Not restarted (-NoRestart)'" } else { "sudo docker compose up -d --force-recreate" }
$remote = @"
set -e
D=$RemoteDir
sudo mkdir -p `$D/data/config `$D/data/mods
sudo install -m 644 $tmp/compose.yml $tmp/.env `$D/
sudo rm -f `$D/data/mods/duo-stars*_*.zip `$D/data/mods/wax-o_*.zip
sudo cp $tmp/mods/* `$D/data/mods/
sudo cp $tmp/config/* `$D/data/config/
sudo chown -R 845:845 `$D/data
sudo chmod 600 `$D/data/config/server-settings.json
rm -rf $tmp
cd `$D
$restart
"@
$remote.Replace("`r`n", "`n") | ssh $VpsHost "bash -s"
if ($LASTEXITCODE -ne 0) { throw "Remote step failed" }
Remove-Item $stage -Recurse -Force

Write-Host ""
Write-Host "Deployed with:" -ForegroundColor Green
$zips | ForEach-Object { Write-Host "  $(Split-Path -Leaf $_)" }
Write-Host "These versions must be on the mod portal for players to download them."
Write-Host "Follow the server: ssh $VpsHost 'sudo docker logs -f factorio'"
