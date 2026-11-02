<#
  Draws thumbnail.png (144x144, the mod portal size): two stars orbiting each
  other on a night sky. Re-run after changing the colours or the title.

  Usage: powershell -ExecutionPolicy Bypass -File tools\make-thumbnail.ps1
#>
Add-Type -AssemblyName System.Drawing

$size = 144
$repo = Split-Path -Parent $PSScriptRoot
$bitmap = New-Object System.Drawing.Bitmap $size, $size
$g = [System.Drawing.Graphics]::FromImage($bitmap)
$g.SmoothingMode = [System.Drawing.Drawing2D.SmoothingMode]::AntiAlias
$g.TextRenderingHint = [System.Drawing.Text.TextRenderingHint]::AntiAliasGridFit

# Night sky gradient.
$sky = New-Object System.Drawing.Drawing2D.LinearGradientBrush (New-Object System.Drawing.Point 0, 0), (New-Object System.Drawing.Point 0, $size),
  ([System.Drawing.Color]::FromArgb(255, 12, 16, 40)), ([System.Drawing.Color]::FromArgb(255, 40, 20, 60))
$g.FillRectangle($sky, 0, 0, $size, $size)

# Faint background stars at fixed positions.
$dots = @(@(12, 18), @(30, 100), @(120, 22), @(132, 90), @(70, 12), @(100, 128), @(18, 60), @(126, 60), @(52, 120))
foreach ($d in $dots) { $g.FillEllipse([System.Drawing.Brushes]::White, $d[0], $d[1], 2, 2) }

# Shared orbit.
$orbit = New-Object System.Drawing.Pen ([System.Drawing.Color]::FromArgb(110, 255, 255, 255)), 1.5
$g.DrawEllipse($orbit, 30, 38, 84, 50)

function Draw-Star($cx, $cy, $radius, $color) {
  $glow = New-Object System.Drawing.SolidBrush ([System.Drawing.Color]::FromArgb(70, $color.R, $color.G, $color.B))
  $g.FillEllipse($glow, $cx - $radius * 2, $cy - $radius * 2, $radius * 4, $radius * 4)
  $core = New-Object System.Drawing.SolidBrush $color
  $g.FillEllipse($core, $cx - $radius, $cy - $radius, $radius * 2, $radius * 2)
}
Draw-Star 46 56 11 ([System.Drawing.Color]::FromArgb(255, 255, 200, 90))
Draw-Star 100 70 9 ([System.Drawing.Color]::FromArgb(255, 120, 190, 255))

$font = New-Object System.Drawing.Font "Segoe UI", 17, ([System.Drawing.FontStyle]::Bold), ([System.Drawing.GraphicsUnit]::Pixel)
$format = New-Object System.Drawing.StringFormat
$format.Alignment = [System.Drawing.StringAlignment]::Center
$g.DrawString("DUO STARS", $font, [System.Drawing.Brushes]::White, (New-Object System.Drawing.RectangleF 0, 108, $size, 30), $format)

$bitmap.Save((Join-Path $repo "thumbnail.png"), [System.Drawing.Imaging.ImageFormat]::Png)
$g.Dispose(); $bitmap.Dispose()
Write-Host "thumbnail.png written"
