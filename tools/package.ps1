<#
  Builds the mod zip for the Factorio mod portal: dist\duo-stars_<version>.zip,
  containing a single "duo-stars_<version>" folder. Development files (tools,
  tests, git) are left out.

  Usage: powershell -ExecutionPolicy Bypass -File tools\package.ps1
#>
Add-Type -AssemblyName System.IO.Compression
Add-Type -AssemblyName System.IO.Compression.FileSystem

$repo = Split-Path -Parent $PSScriptRoot
$info = Get-Content (Join-Path $repo "info.json") -Raw | ConvertFrom-Json
$folder = "$($info.name)_$($info.version)"
$dist = Join-Path $repo "dist"
$zipPath = Join-Path $dist "$folder.zip"

New-Item -ItemType Directory -Force $dist | Out-Null
Remove-Item $zipPath -ErrorAction SilentlyContinue

$excluded = @("tools", "dist", ".test", ".git", ".vscode", "art-sources")
$files = Get-ChildItem $repo -Recurse -File | Where-Object {
  $relative = $_.FullName.Substring($repo.Length + 1)
  $top = $relative.Split("\")[0]
  -not ($excluded -contains $top) -and $_.Name -notin @(".gitignore", ".gitattributes")
}

# Entries must use "/" separators: Windows PowerShell's Compress-Archive writes
# "\", which Factorio rejects.
$zip = [System.IO.Compression.ZipFile]::Open($zipPath, [System.IO.Compression.ZipArchiveMode]::Create)
try {
  foreach ($file in $files) {
    $relative = $file.FullName.Substring($repo.Length + 1).Replace("\", "/")
    [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($zip, $file.FullName, "$folder/$relative") | Out-Null
  }
} finally {
  $zip.Dispose()
}
Write-Host "Built $zipPath ($($files.Count) files)"
