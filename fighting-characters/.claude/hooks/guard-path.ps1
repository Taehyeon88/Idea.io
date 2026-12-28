# PreToolUse: block file edits outside this workspace.
# Keep this file ASCII-only: Windows PowerShell 5.1 misreads UTF-8 without a BOM.
$reader = New-Object System.IO.StreamReader([Console]::OpenStandardInput(), (New-Object System.Text.UTF8Encoding($false)))
$data = $reader.ReadToEnd() | ConvertFrom-Json

$path = $data.tool_input.file_path
if (-not $path) { $path = $data.tool_input.notebook_path }
if (-not $path) { exit 0 }

$root = [System.IO.Path]::GetFullPath((Join-Path $PSScriptRoot '..\..'))
if (-not [System.IO.Path]::IsPathRooted($path)) {
    $base = $data.cwd
    if (-not $base) { $base = $root }
    $path = Join-Path $base $path
}
$full = [System.IO.Path]::GetFullPath($path)

# Claude's own memory, plan and scratchpad folders stay writable.
$allowed = @(
    $root,
    (Join-Path $env:USERPROFILE '.claude\projects'),
    (Join-Path $env:USERPROFILE '.claude\plans'),
    (Join-Path $env:LOCALAPPDATA 'Temp\claude')
)
foreach ($dir in $allowed) {
    $prefix = $dir.TrimEnd('\') + '\'
    if ($full.StartsWith($prefix, [System.StringComparison]::OrdinalIgnoreCase)) { exit 0 }
}

$message = "Blocked: $full is outside this workspace ($root). Work only inside the workspace, or ask the user."
$bytes = [System.Text.Encoding]::UTF8.GetBytes($message)
$stderr = [Console]::OpenStandardError()
$stderr.Write($bytes, 0, $bytes.Length)
$stderr.Flush()
exit 2
