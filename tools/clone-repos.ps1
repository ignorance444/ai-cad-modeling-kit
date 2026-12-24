# Windows PowerShell 5.1+. Existing directories are never overwritten.
[CmdletBinding()]
param([ValidateRange(1, 1048576)][int]$WarnMiB = 1024)

$ErrorActionPreference = 'Stop'
$repos = [ordered]@{
    'chili3d'          = 'xiangechen/chili3d'
    'cadam'            = 'Adam-CAD/CADAM'
    'text-to-cad'      = 'earthtojake/text-to-cad'
    'cadquery'         = 'CadQuery/cadquery'
    'cq-editor'        = 'CadQuery/CQ-editor'
    'build123d'        = 'build123d/build123d'
    'build123d-mcp'    = 'pzfreo/build123d-mcp'
    'agentcad'         = 'jdilla1277/agentcad'
    'cascade-studio'   = 'zalo/CascadeStudio'
    'build123d-studio' = 'bernhard-42/build123d-studio'
}

function Get-RepoBytes([string]$Path) {
    # Include hidden .git files, but never follow junctions or symbolic links.
    [long]$bytes = 0
    foreach ($item in (Get-ChildItem -LiteralPath $Path -Force)) {
        if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { continue }
        if ($item.PSIsContainer) { $bytes += Get-RepoBytes $item.FullName }
        else { $bytes += $item.Length }
    }
    return $bytes
}

$report = Join-Path $PSScriptRoot 'clone-report.csv'
if (Test-Path -LiteralPath $report -PathType Leaf) {
    Remove-Item -LiteralPath $report
}
$results = @()
$oldPrompt = $env:GIT_TERMINAL_PROMPT
try {
    $env:GIT_TERMINAL_PROMPT = '0'
    foreach ($name in $repos.Keys) {
        $url = "https://github.com/$($repos[$name]).git"
        $path = Join-Path $PSScriptRoot $name
        $status = 'Skipped'
        $reason = 'Directory already exists'
        $bytes = 0
        Write-Host "[$name] $url"
        try {
            if (!(Test-Path -LiteralPath $path)) {
                # Git also writes normal progress to stderr in Windows PowerShell 5.1.
                $ErrorActionPreference = 'Continue'
                try {
                    $output = & git clone --depth 1 --single-branch $url $path 2>&1
                    $code = $LASTEXITCODE
                } finally { $ErrorActionPreference = 'Stop' }
                if ($code -ne 0) { throw "git exit $code - $($output -join ' ')" }
                $status = 'Cloned'
                $reason = ''
            }
        } catch {
            $status = 'Failed'
            $reason = $_.Exception.Message
        }
        try {
            if ($status -ne 'Failed' -or (Test-Path -LiteralPath $path)) {
                $item = Get-Item -LiteralPath $path -Force
                if (!$item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
                    throw 'Not a regular directory'
                }
                $bytes = Get-RepoBytes $path
                if ($bytes -gt ($WarnMiB * 1MB)) {
                    $reason = "$reason Size exceeds $WarnMiB MiB after checkout".Trim()
                    Write-Warning "$name - $reason"
                }
            }
        } catch {
            $status = 'Failed'
            $bytes = $null
            $reason = "$reason Size unknown - $($_.Exception.Message)".Trim()
            Write-Warning "$name - $reason"
        }
        $mib = if ($null -ne $bytes) { [math]::Round($bytes / 1MB, 2) }
        $results += [pscustomobject]@{
            Repo = $name
            Status = $status
            Bytes = $bytes
            MiB = $mib
            Reason = $reason
            URL = $url
        }
        $results | Export-Csv -NoTypeInformation -Encoding UTF8 -LiteralPath $report
        $size = if ($null -eq $mib) { 'unknown' } else { '{0:N2} MiB' -f $mib }
        Write-Host "  $status $size $reason"
    }
} finally { $env:GIT_TERMINAL_PROMPT = $oldPrompt }

$total = ($results | Where-Object { $null -ne $_.Bytes } | Measure-Object -Property Bytes -Sum).Sum
Write-Host ('Measured total: {0} bytes ({1:N2} MiB). Report: {2}' -f $total, ($total / 1MB), $report)
$free = [IO.DriveInfo]::new('D:\').AvailableFreeSpace
Write-Host ('D: free space: {0:N2} MiB ({1:N2} GiB)' -f ($free / 1MB), ($free / 1GB))
if ($results.Status -contains 'Failed') { exit 1 }
