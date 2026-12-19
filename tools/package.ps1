<#
  Builds the mod zips for the Factorio mod portal, in dist\.

  The portal caps the size of a zip (about 250 MB), so Duo Stars ships as
  several mods: duo-stars (code, texts and the small graphics) and graphics
  packs that it requires. lib/graphics-packs.lua says which folder of
  graphics/ goes into which pack; tools/graphics-packs.json gives each pack
  its title and version.

  - duo-stars_<version>.zip: only what the game reads (info.json, changelog,
    thumbnail, licence, root .lua files, graphics, lib, locale, migrations,
    prototypes, scripts), minus the files of the packs. Its info.json
    requires each pack at its current version or later.
  - <pack>_<pack version>.zip for each pack. A pack has its own version: a
    release of duo-stars alone does not need new packs. When the files of a
    pack change, the build stops until its version is raised in
    tools/graphics-packs.json; the new content hash is then recorded there.

  Every zip must stay under 240 MB. The info.json of the repository requires
  no pack, so a development checkout loads alone with all of graphics/.

  Usage: powershell -ExecutionPolicy Bypass -File tools\package.ps1
#>
$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$repo = Split-Path -Parent $PSScriptRoot
$info = Get-Content (Join-Path $repo "info.json") -Raw | ConvertFrom-Json
$dist = Join-Path $repo "dist"
$maxBytes = 240MB
$packsJsonPath = Join-Path $PSScriptRoot "graphics-packs.json"
$packs = Get-Content $packsJsonPath -Raw | ConvertFrom-Json
$graphicsDir = Join-Path $repo "graphics"

New-Item -ItemType Directory -Force $dist | Out-Null
$utf8 = New-Object System.Text.UTF8Encoding($false)
$skipped = @("Thumbs.db", "desktop.ini", ".gitignore", ".gitattributes")

# --- Which pack ships each file (lib/graphics-packs.lua) -----------------------
$folderPack = @{}
foreach ($line in Get-Content (Join-Path $repo "lib\graphics-packs.lua")) {
  if ($line -match '^\s*\["([^"]+)"\]\s*=\s*"([^"]+)"') { $folderPack[$Matches[1]] = $Matches[2] }
}
foreach ($pack in ($folderPack.Values | Sort-Object -Unique)) {
  if (-not $packs.$pack) { throw "$pack (lib/graphics-packs.lua) is missing from tools/graphics-packs.json" }
}

# Same rule as graphics.pack in lib/graphics.lua: the longest matching folder wins.
function Get-Pack([string]$relative) {
  $folder = $relative
  while ($folder.Contains("/")) {
    $folder = $folder.Substring(0, $folder.LastIndexOf("/"))
    if ($folderPack.ContainsKey($folder)) { return $folderPack[$folder] }
  }
  return "duo-stars"
}

# --- Helpers ---------------------------------------------------------------------
function Get-Relative($file) { return $file.FullName.Substring($repo.Length + 1).Replace("\", "/") }

# PowerShell 5 escapes < and > as \u003c and \u003e: keep them readable.
function ConvertTo-InfoJson($object) {
  return (ConvertTo-Json $object -Depth 5).Replace('\u003e', '>').Replace('\u003c', '<')
}

function Get-Files([string[]]$names) {
  $result = @()
  foreach ($name in $names) {
    $path = Join-Path $repo $name
    if (-not (Test-Path $path)) { continue }
    $item = Get-Item $path
    if ($item.PSIsContainer) {
      $result += Get-ChildItem $path -Recurse -File | Where-Object { $_.Name -notin $skipped }
    } else {
      $result += $item
    }
  }
  return $result
}

# Content hash of a pack: its file paths and their contents.
function Get-ContentHash($files) {
  $sha = [System.Security.Cryptography.SHA256]::Create()
  $lines = foreach ($file in ($files | Sort-Object { Get-Relative $_ })) {
    "$(Get-Relative $file) $((Get-FileHash $file.FullName -Algorithm SHA256).Hash)"
  }
  $bytes = [System.Text.Encoding]::UTF8.GetBytes(($lines -join "`n"))
  return ([BitConverter]::ToString($sha.ComputeHash($bytes))).Replace("-", "").ToLower()
}

# Writes dist\<name>_<version>.zip with one "<name>_<version>" folder: $files
# are repository files, $texts maps a path in the mod to its content.
function Write-ModZip([string]$name, [string]$version, $files, [hashtable]$texts) {
  $folder = "${name}_$version"
  $zipPath = Join-Path $dist "$folder.zip"
  Remove-Item $zipPath -ErrorAction SilentlyContinue
  # Entries must use "/" separators: Windows PowerShell's Compress-Archive
  # writes "\", which Factorio rejects.
  $zip = [System.IO.Compression.ZipFile]::Open($zipPath, [System.IO.Compression.ZipArchiveMode]::Create)
  try {
    foreach ($relative in $texts.Keys) {
      $entry = $zip.CreateEntry("$folder/$relative")
      $writer = New-Object System.IO.StreamWriter($entry.Open(), $utf8)
      try { $writer.Write($texts[$relative]) } finally { $writer.Dispose() }
    }
    foreach ($file in $files) {
      $relative = Get-Relative $file
      if ($texts.ContainsKey($relative)) { continue }
      [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $file.FullName, "$folder/$relative") | Out-Null
    }
  } finally {
    $zip.Dispose()
  }
  $size = (Get-Item $zipPath).Length
  Write-Host ("Built $folder.zip ($(@($files).Count) files, {0:N0} MB)" -f ($size / 1MB))
  if ($size -gt $maxBytes) {
    Remove-Item $zipPath
    throw ("$folder.zip is {0:N0} MB, over {1:N0} MB: split this pack (lib/graphics-packs.lua)" -f ($size / 1MB), ($maxBytes / 1MB))
  }
}

# --- Sort the files ----------------------------------------------------------------
foreach ($name in @("info.json", "changelog.txt", "thumbnail.png", "LICENSE", "CREDITS.md")) {
  if (-not (Test-Path (Join-Path $repo $name))) { throw "Missing $name" }
}
$byPack = @{ "duo-stars" = @() }
foreach ($pack in $packs.PSObject.Properties.Name) { $byPack[$pack] = @() }
$byPack["duo-stars"] += Get-Files @("info.json", "changelog.txt", "thumbnail.png", "LICENSE", "CREDITS.md")
$byPack["duo-stars"] += Get-ChildItem $repo -File -Filter "*.lua"
$byPack["duo-stars"] += Get-Files @("lib", "locale", "migrations", "prototypes", "scripts", "sound")
foreach ($file in (Get-Files @("graphics"))) {
  $byPack[(Get-Pack (Get-Relative $file).Substring("graphics/".Length))] += $file
}

# --- Graphics packs -----------------------------------------------------------------
$hashesChanged = $false
foreach ($pack in $packs.PSObject.Properties.Name) {
  $meta = $packs.$pack
  $files = @($byPack[$pack])
  if ($files.Count -eq 0) { throw "$pack has no files: check lib/graphics-packs.lua" }
  $hash = Get-ContentHash $files
  $zipPath = Join-Path $dist "${pack}_$($meta.version).zip"
  if ($meta.hash -and $meta.hash -ne $hash) {
    throw "The files of $pack changed: raise its version in tools/graphics-packs.json (now $($meta.version)) and clear its hash"
  }
  if ($meta.hash -eq $hash -and (Test-Path $zipPath)) {
    Write-Host "Unchanged: ${pack}_$($meta.version).zip (already in dist)"
    continue
  }
  $packInfo = [ordered]@{
    name = $pack
    version = $meta.version
    title = $meta.title
    author = $info.author
    description = $meta.description
    factorio_version = $info.factorio_version
    dependencies = @("base >= 2.1.0")
  }
  $packFiles = $files + @(Get-Files @("thumbnail.png", "LICENSE", "CREDITS.md"))
  Write-ModZip $pack $meta.version $packFiles @{ "info.json" = (ConvertTo-InfoJson $packInfo) }
  if ($meta.hash -ne $hash) { $meta.hash = $hash; $hashesChanged = $true }
}
if ($hashesChanged) {
  [System.IO.File]::WriteAllText($packsJsonPath, ((ConvertTo-Json $packs -Depth 5) + "`n"), $utf8)
  Write-Host "Recorded the new pack hashes in tools/graphics-packs.json: commit it with this release" -ForegroundColor Yellow
}

# --- duo-stars ----------------------------------------------------------------------
$released = Get-Content (Join-Path $repo "info.json") -Raw | ConvertFrom-Json
$released.dependencies = @($released.dependencies) +
  ($packs.PSObject.Properties.Name | ForEach-Object { "$_ >= $($packs.$_.version)" })
Write-ModZip "duo-stars" $info.version $byPack["duo-stars"] @{ "info.json" = (ConvertTo-InfoJson $released) }
