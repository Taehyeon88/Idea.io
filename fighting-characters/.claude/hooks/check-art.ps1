# PostToolUse: check 2-design.md against the art standard (head ratio and palette).
# Keep this file ASCII-only: Windows PowerShell 5.1 misreads UTF-8 without a BOM.
$reader = New-Object System.IO.StreamReader([Console]::OpenStandardInput(), (New-Object System.Text.UTF8Encoding($false)))
$data = $reader.ReadToEnd() | ConvertFrom-Json

$path = $data.tool_input.file_path
if (-not $path) { exit 0 }

$root = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
if (-not [System.IO.Path]::IsPathRooted($path)) {
    $base = $data.cwd
    if (-not $base) { $base = $root }
    $path = Join-Path $base $path
}
$full = [System.IO.Path]::GetFullPath($path)

$pattern = '^' + [regex]::Escape($root.TrimEnd('\') + '\characters\') + '[^\\]+\\2-design\.md$'
if ($full -notmatch $pattern -or -not (Test-Path -LiteralPath $full)) { exit 0 }

# The palette table in references is the only source: | no | name | #light | #shade |
$palette = @{}
foreach ($file in Get-ChildItem -LiteralPath (Join-Path $root 'references') -Filter *.md) {
    foreach ($line in [System.IO.File]::ReadAllLines($file.FullName, [System.Text.Encoding]::UTF8)) {
        if ($line -match '^\|\s*(\d+)\s*\|[^|]+\|\s*(#[0-9A-Fa-f]{6})\s*\|\s*(#[0-9A-Fa-f]{6})\s*\|\s*$') {
            $palette[$Matches[2].ToUpper()] = [int]$Matches[1]
            $palette[$Matches[3].ToUpper()] = [int]$Matches[1]
        }
    }
}

$problems = @()
if ($palette.Count -ne 24) { $problems += "palette table in references is broken: expected 24 values, found $($palette.Count)" }

$inColors = $false
$used = @{}
foreach ($line in [System.IO.File]::ReadAllLines($full, [System.Text.Encoding]::UTF8)) {
    # "N heads tall" (deungsin)
    foreach ($m in [regex]::Matches($line, '(\d+(?:\.\d+)?)\s*\uB4F1\uC2E0')) {
        $ratio = [double]::Parse($m.Groups[1].Value, [Globalization.CultureInfo]::InvariantCulture)
        if ($ratio -lt 6 -or $ratio -gt 7) { $problems += "head ratio must be 6 to 7: found $ratio" }
    }
    # Section "## saeksang" (colors)
    if ($line -match '^##\s+(.+?)\s*$') { $inColors = $Matches[1] -match '^\uC0C9\uC0C1'; continue }
    if (-not $inColors -or $line -notmatch '^\|') { continue }
    # Rows marked "seji an-" (not counted) hold white, black, skin and tiny accents.
    if ($line -match '\uC138\uC9C0 \uC54A') { continue }
    foreach ($m in [regex]::Matches($line, '#[0-9A-Fa-f]{6}(?![0-9A-Fa-f])')) {
        $hex = $m.Value.ToUpper()
        if ($palette.ContainsKey($hex)) { $used[$palette[$hex]] = $true }
        else { $problems += "color is not in the palette: $hex" }
    }
}
if ($used.Count -gt 3) { $problems += "only 3 palette colors are allowed: found numbers $(($used.Keys | Sort-Object) -join ', ')" }
if ($problems.Count -eq 0) { exit 0 }

$message = "2-design.md breaks the art standard. Follow the art-standard skill. If the user has not chosen the replacement colors yet, do not pick for them: report this and ask.`n" + (($problems | Select-Object -Unique) -join "`n")
$bytes = [System.Text.Encoding]::UTF8.GetBytes($message)
$stderr = [Console]::OpenStandardError()
$stderr.Write($bytes, 0, $bytes.Length)
$stderr.Flush()
exit 2
