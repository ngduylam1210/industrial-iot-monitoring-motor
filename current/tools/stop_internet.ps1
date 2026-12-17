$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$recordPath = Join-Path $projectRoot 'current/.local/web/latest.json'
if (-not (Test-Path -LiteralPath $recordPath)) {
    Write-Host 'Không có phiên Internet được ghi nhận.'
    exit 0
}
$record = Get-Content -Raw -Encoding utf8 -LiteralPath $recordPath | ConvertFrom-Json
$launcherScript = (Join-Path $PSScriptRoot 'start_web.ps1').Replace('/', '\')
$agentScript = (Join-Path $projectRoot 'current/STM32_Project/scripts/motor_agent.py').Replace('/', '\')
$launcher = Get-CimInstance Win32_Process -Filter ('ProcessId = ' + [int]$record.launcher_pid)
$tunnel = Get-CimInstance Win32_Process -Filter ('ProcessId = ' + [int]$record.tunnel_pid)
$launcherMatches = $launcher -and $launcher.CommandLine -and $launcher.CommandLine.Replace('/', '\').Contains($launcherScript)
if ($tunnel -and $tunnel.Name -eq 'cloudflared.exe' -and ($tunnel.CommandLine -like '*http://127.0.0.1:8765*' -or ($launcherMatches -and $record.mode -eq 'named' -and $tunnel.ParentProcessId -eq $record.launcher_pid -and $tunnel.CommandLine -match '\btunnel\b.*\brun\b'))) {
    Stop-Process -Id $tunnel.ProcessId -ErrorAction SilentlyContinue
}
if ($launcherMatches) {
    $children = Get-CimInstance Win32_Process -Filter ('ParentProcessId = ' + [int]$launcher.ProcessId)
    foreach ($child in $children) {
        if ($child.Name -eq 'python.exe' -and $child.CommandLine.Replace('/', '\').Contains($agentScript)) {
            Stop-Process -Id $child.ProcessId -ErrorAction SilentlyContinue
        }
    }
    Stop-Process -Id $launcher.ProcessId -ErrorAction SilentlyContinue
}
Write-Host 'Đã dừng các tiến trình Internet khớp phiên đã ghi nhận. URL tạm không còn được phục vụ.'
