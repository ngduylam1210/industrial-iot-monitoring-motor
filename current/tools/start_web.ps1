param(
    [switch]$Lan,
    [switch]$SecureCookie,
    [switch]$Internet,
    [string]$TunnelToken,
    [string]$PublicHostname,
    [string]$PortName
)
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
$OutputEncoding = [Text.UTF8Encoding]::new($false)
$env:PYTHONUTF8 = '1'
$projectRoot = Split-Path (Split-Path $PSScriptRoot -Parent) -Parent
$dashboardPath = Join-Path $projectRoot 'current/dashboard'
if ($Internet -and $Lan) { throw 'Chỉ chọn -Internet hoặc -Lan.' }
$authEnvPath = Join-Path $projectRoot '.env'
if (Test-Path -LiteralPath $authEnvPath) {
    foreach ($authEnvLine in Get-Content -Encoding utf8 -LiteralPath $authEnvPath) {
        if ($authEnvLine -match '^\s*(MOTOR_ADMIN_USER|MOTOR_ADMIN_PASSWORD|MOTOR_AUTH_DB|CLOUDFLARE_TUNNEL_TOKEN|CLOUDFLARE_PUBLIC_HOSTNAME|SUPABASE_URL|SUPABASE_SERVICE_ROLE_KEY|SUPABASE_ANON_KEY|SUPABASE_SYNC_ENABLED|SUPABASE_DEVICE_ID)\s*=(.*)$') {
            $authEnvKey = $Matches[1]
            $authEnvValue = $Matches[2].Trim().Trim('"').Trim("'")
            if (-not [Environment]::GetEnvironmentVariable($authEnvKey, 'Process')) {
                [Environment]::SetEnvironmentVariable($authEnvKey, $authEnvValue, 'Process')
            }
        }
    }
}
$explicitTunnelToken = -not [string]::IsNullOrWhiteSpace($TunnelToken)
if (-not $TunnelToken) { $TunnelToken = $env:CLOUDFLARE_TUNNEL_TOKEN }
if (-not $PublicHostname) { $PublicHostname = $env:CLOUDFLARE_PUBLIC_HOSTNAME }
$namedTunnel = ($Internet -or $explicitTunnelToken) -and -not [string]::IsNullOrWhiteSpace($TunnelToken)
if ($namedTunnel) {
    $Internet = $true
    if ($Lan) { throw 'Named Tunnel chỉ dùng origin loopback; bỏ -Lan.' }
    if ($PublicHostname -notmatch '^(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]*[a-zA-Z0-9])?\.)+[a-zA-Z]{2,}$') { throw 'Cần CLOUDFLARE_PUBLIC_HOSTNAME, ví dụ iot-monitoring.ten-mien.vn (không có https/path).' }
    # Không đưa token vào command line hoặc latest.json.
    $env:TUNNEL_TOKEN = $TunnelToken
}
$tunnelExecutable = $null
if ($Internet) {
    & python -B (Join-Path $PSScriptRoot 'check_public_web.py')
    if ($LASTEXITCODE -ne 0) { throw 'Chưa mở Internet: hoàn tất cấu hình Admin trên local.' }
    $portProbe = [Net.Sockets.TcpClient]::new()
    try {
        $portProbe.Connect('127.0.0.1', 8765)
        throw 'Cổng 8765 đang được dùng. Dừng agent cũ bằng Ctrl+C rồi chạy lại với -Internet.'
    } catch [Net.Sockets.SocketException] {
        # Không có listener: script sẽ khởi động agent riêng.
    } finally { $portProbe.Dispose() }
    $installedTunnel = Get-Command cloudflared -ErrorAction SilentlyContinue
    if ($installedTunnel) { $tunnelExecutable = $installedTunnel.Source }
    else {
        $portableDirectory = Join-Path $projectRoot 'current/.local/bin'
        [void](New-Item -ItemType Directory -Force -Path $portableDirectory)
        $tunnelExecutable = Join-Path $portableDirectory 'cloudflared.exe'
        if (-not (Test-Path -LiteralPath $tunnelExecutable)) {
            Write-Host 'Đang tải cloudflared portable từ kho chính thức Cloudflare...'
            [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
            $downloadPath = Join-Path $portableDirectory 'cloudflared.download'
            Invoke-WebRequest -UseBasicParsing -Uri 'https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe' -OutFile $downloadPath -TimeoutSec 120
            Move-Item -LiteralPath $downloadPath -Destination $tunnelExecutable -Force
        }
    }
}
Push-Location $dashboardPath
try {
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Dashboard build failed; web server was not started.' }
} finally { Pop-Location }

Write-Host 'Đăng nhập bằng tài khoản Admin đã cấp. Cài mới: admin / MotorAdmin!2026; bắt buộc đổi mật khẩu trước khi dùng.'
Write-Host 'IoT Monitoring: http://127.0.0.1:8765/iot-monitoring/'
$agentArguments = @('-B', (Join-Path $projectRoot 'current/STM32_Project/scripts/motor_agent.py'), '--web')
if ($Lan) { $agentArguments += @('--host', '0.0.0.0') }
if ($SecureCookie -or $Internet) { $agentArguments += '--secure-cookie' }
if ($PortName) { $agentArguments += @('--port', $PortName) }
$tunnelProcess = $null
$agentExitCode = 1
try {
    if ($Internet) {
        $webRunDirectory = Join-Path $projectRoot 'current/.local/web'
        [void](New-Item -ItemType Directory -Force -Path $webRunDirectory)
        $runStamp = Get-Date -Format 'yyyyMMdd-HHmmss-fff'
        $tunnelLog = Join-Path $webRunDirectory ('tunnel-' + $runStamp + '.log')
        $tunnelOutput = Join-Path $webRunDirectory ('tunnel-' + $runStamp + '.out.log')
        $tunnelArguments = @('tunnel', '--no-autoupdate', '--protocol', 'http2')
        if ($namedTunnel) { $tunnelArguments += @('run') }
        else { $tunnelArguments += @('--url', 'http://127.0.0.1:8765') }
        $tunnelProcess = Start-Process -FilePath $tunnelExecutable -ArgumentList $tunnelArguments -WindowStyle Hidden -PassThru -RedirectStandardError $tunnelLog -RedirectStandardOutput $tunnelOutput
        $deadline = (Get-Date).AddSeconds(45)
        $publicUrl = $null
        while ((Get-Date) -lt $deadline -and -not $tunnelProcess.HasExited) {
            if (Test-Path -LiteralPath $tunnelLog) {
                $tunnelText = Get-Content -Raw -LiteralPath $tunnelLog -ErrorAction SilentlyContinue
                if ($namedTunnel -and $tunnelText -match 'Registered tunnel connection') {
                    $publicUrl = 'https://' + $PublicHostname
                    break
                }
                if (-not $namedTunnel -and $tunnelText -match 'https://[a-z0-9-]+\.trycloudflare\.com') {
                    $publicUrl = $Matches[0]
                    break
                }
            }
            Start-Sleep -Milliseconds 300
        }
        if (-not $publicUrl) { throw ('Chưa tạo được URL HTTPS. Xem log: ' + $tunnelLog) }
        $publicUrl += '/iot-monitoring/'
        @{ url = $publicUrl; mode = $(if ($namedTunnel) { 'named' } else { 'quick' }); tunnel_pid = $tunnelProcess.Id; launcher_pid = $PID; created_at = (Get-Date).ToString('o') } | ConvertTo-Json | Set-Content -Encoding utf8 -LiteralPath (Join-Path $webRunDirectory 'latest.json')
        Write-Host ('WEB INTERNET: ' + $publicUrl) -ForegroundColor Green
        Write-Host 'Mở URL HTTPS ở trên; Quick Tunnel đổi URL khi chạy lại. Named Tunnel giữ hostname; PC phải luôn hoạt động.'
        Write-Host 'Ctrl+C để dừng agent và tunnel. Đóng trình duyệt không phải lệnh dừng motor.'
    }
    & python @agentArguments
    $agentExitCode = $LASTEXITCODE
} finally {
    if ($tunnelProcess -and -not $tunnelProcess.HasExited) {
        Stop-Process -Id $tunnelProcess.Id -ErrorAction SilentlyContinue
    }
}
exit $agentExitCode
