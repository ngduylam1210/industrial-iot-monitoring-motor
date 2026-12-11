# Fix motor không quay - tạm tắt bảo vệ để debug
$filePath = "d:\HOANG\nckh\motor\Core\Src\main.c"
$content = [System.IO.File]::ReadAllText($filePath, [System.Text.Encoding]::UTF8)

# ============================================================
# FIX 1: Tạm tắt Check_Protection
# Thay toàn bộ nội dung hàm Check_Protection
# ============================================================

# Tìm đoạn "/* Khong kiem tra bao ve" đến "warning_flag = 0;" cuối cùng trong hàm
# Approach: tìm dòng đặc trưng và thay thế

# Thay dòng guard cũ bằng return ngay lập tức
$oldGuard = "    /* Khong kiem tra bao ve neu INA219 khong ket noi */"
$newGuard = @"
    /* ====== TAM TAT BAO VE DE DEBUG ======
     * Neu motor quay duoc = loi do bao ve gia
     * Neu motor van khong quay = loi phan cung
     * ======================================= */
    critical_flag = 0;
    warning_flag  = 0;
    return;  /* TAM TAT - xoa dong nay sau khi debug xong */

    /* Khong kiem tra bao ve neu INA219 khong ket noi */
"@

if ($content.Contains($oldGuard)) {
    $content = $content.Replace($oldGuard, $newGuard)
    Write-Host "[FIX 1] Tam tat Check_Protection de debug"
} else {
    Write-Host "[SKIP 1] Khong tim thay Check_Protection guard"
}

# ============================================================
# FIX 2: LCD dòng 2 hiển thị flags để debug
# ============================================================
$oldLcd = 'snprintf(lcd_buf, sizeof(lcd_buf), "Speed: %4d RPM  ", rpm_val);'
$newLcd = 'snprintf(lcd_buf, sizeof(lcd_buf), "R:%4d F:%d%d     ", rpm_val, critical_flag, warning_flag);'

if ($content.Contains($oldLcd)) {
    $content = $content.Replace($oldLcd, $newLcd)
    Write-Host "[FIX 2] LCD dong 2: RPM + flags"
} else {
    Write-Host "[SKIP 2] Khong tim thay LCD Speed line"
}

# ============================================================
# FIX 3: Thêm Motor_Control ngay sau PWM_Start để đảm bảo duty
# ============================================================
$oldPwmStart = "HAL_TIM_PWM_Start(&htim2, TIM_CHANNEL_2);"
$newPwmStart = @"
HAL_TIM_PWM_Start(&htim2, TIM_CHANNEL_2);
  Motor_Control(1, PWM_DUTY_100);  /* Chay motor ngay 100% */
"@

# Only add if not already added
if ($content.Contains($oldPwmStart) -and -not $content.Contains("Chay motor ngay")) {
    $content = $content.Replace($oldPwmStart, $newPwmStart)
    Write-Host "[FIX 3] Them Motor_Control ngay sau PWM_Start"
} else {
    Write-Host "[SKIP 3] Motor_Control da co hoac khong tim thay PWM_Start"
}

# Write
[System.IO.File]::WriteAllText($filePath, $content, [System.Text.Encoding]::UTF8)
Write-Host ""
Write-Host "========================================="
Write-Host "DONE! Nap code va kiem tra:"
Write-Host "  Motor QUAY  -> Loi bao ve gia"  
Write-Host "  KHONG QUAY  -> Loi phan cung DRV8871"
Write-Host "========================================="
