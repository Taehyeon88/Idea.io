# PostToolUse: compare a character document with its template's "##" headings.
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

$pattern = '^' + [regex]::Escape($root.TrimEnd('\') + '\characters\') + '[^\\]+\\([1-4]-[a-z]+\.md)$'
if ($full -notmatch $pattern) { exit 0 }
$template = Join-Path $root ('templates\' + $Matches[1])
if (-not (Test-Path -LiteralPath $template) -or -not (Test-Path -LiteralPath $full)) { exit 0 }

# Returns heading -> whether the section has any content.
function Get-SectionMap([string]$file) {
    $map = [ordered]@{}
    $current = $null
    foreach ($line in [System.IO.File]::ReadAllLines($file, [System.Text.Encoding]::UTF8)) {
        if ($line -match '^##\s+(.+?)\s*$') {
            $current = $Matches[1]
            $map[$current] = $false
        } elseif ($current -and $line.Trim()) {
            $map[$current] = $true
        }
    }
    return $map
}

$required = Get-SectionMap $template
$actual = Get-SectionMap $full
$problems = @()
foreach ($heading in $required.Keys) {
    if (-not $actual.Contains($heading)) { $problems += "missing section: ## $heading" }
    elseif (-not $actual[$heading]) { $problems += "empty section (write TBD if undecided): ## $heading" }
}
if ($problems.Count -eq 0) { exit 0 }

$message = "$(Split-Path $full -Leaf) does not match its template. Fix these:`n" + ($problems -join "`n")
$bytes = [System.Text.Encoding]::UTF8.GetBytes($message)
$stderr = [Console]::OpenStandardError()
$stderr.Write($bytes, 0, $bytes.Length)
$stderr.Flush()
exit 2
