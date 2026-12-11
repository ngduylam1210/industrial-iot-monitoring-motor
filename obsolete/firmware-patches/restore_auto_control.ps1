$path = "d:\HOANG\nckh\motor\Core\Src\main.c"
$utf8 = New-Object System.Text.UTF8Encoding($false)
$content = [System.IO.File]::ReadAllText($path, $utf8)

# 1. Remove debug early return in Check_Protection
$debugCheckBlock = @"
    /* ====== TAM TAT BAO VE DE DEBUG ======
     * Neu motor quay duoc = loi do bao ve gia
     * Neu motor van khong quay = loi phan cung
     * ======================================= */
    critical_flag = 0;
    warning_flag  = 0;
    return;  /* TAM TAT - xoa dong nay sau khi debug xong */
"@

if ($content.Contains("TAM TAT BAO VE DE DEBUG")) {
    $content = $content.Replace($debugCheckBlock, "    /* Da khôi phuc bao ve tu dong */")
    Write-Host "Removed debug block from Check_Protection"
}

# 2. Update while(1) loop
$lines = $content -split "\r?\n"
$whileIndex = -1
for ($i = 0; $i -lt $lines.Length; $i++) {
    if ($lines[$i] -match "while\s*\(\s*1\s*\)") {
        $whileIndex = $i
        break
    }
}

if ($whileIndex -ge 0) {
    $endLoop = -1
    for ($j = $whileIndex; $j -lt $lines.Length; $j++) {
        if ($lines[$j] -match "USER CODE END WHILE") {
            $endLoop = $j
            break
        }
    }

    if ($endLoop -gt 0) {
        $newLines = @()
        for ($k = 0; $k -le $whileIndex; $k++) {
            $newLines += $lines[$k]
        }
        $newLines += "  {"
        $newLines += "    /* ============================================"
        $newLines += "     * BUOC 1: DIEU KHIEN MOTOR TU DONG"
        $newLines += "     * ============================================ */"
        $newLines += "    if (critical_flag) {"
        $newLines += "        Motor_Stop();"
        $newLines += "    } else if (warning_flag) {"
        $newLines += "        if (motor_state == 1) Motor_Control(1, PWM_DUTY_50);      /* Thuan giam 50% */"
        $newLines += "        else if (motor_state == 2) Motor_Control(0, PWM_DUTY_50); /* Nghich giam 50% */"
        $newLines += "        else Motor_Stop();"
        $newLines += "    } else {"
        $newLines += "        if (motor_state == 1) Motor_Control(1, PWM_DUTY_100);     /* Thuan 100% */"
        $newLines += "        else if (motor_state == 2) Motor_Control(0, PWM_DUTY_100);/* Nghich 100% */"
        $newLines += "        else Motor_Stop();"
        $newLines += "    }"
        $newLines += ""
        $newLines += "    /* ============================================"
        $newLines += "     * BUOC 2: CHO LAY MAU"
        $newLines += "     * ============================================ */"
        $newLines += "    HAL_Delay(SAMPLE_PERIOD_MS);"
        $newLines += ""
        $newLines += "    /* ============================================"
        $newLines += "     * BUOC 3: DOC ENCODER -> RPM"
        $newLines += "     * ============================================ */"
        $newLines += "    Read_Encoder();"
        $newLines += ""
        $newLines += "    /* ============================================"
        $newLines += "     * BUOC 4: DOC INA219 -> V, I, P"
        $newLines += "     * ============================================ */"
        $newLines += "    Read_INA219();"
        $newLines += ""
        $newLines += "    /* ============================================"
        $newLines += "     * BUOC 5: KIEM TRA BAO VE"
        $newLines += "     * ============================================ */"
        $newLines += "    Check_Protection();"
        $newLines += ""
        $newLines += "    /* ============================================"
        $newLines += "     * BUOC 6: HIEN THI LCD"
        $newLines += "     * ============================================ */"
        $newLines += "    Update_LCD();"
        $newLines += ""

        for ($m = $endLoop; $m -lt $lines.Length; $m++) {
            $newLines += $lines[$m]
        }

        [System.IO.File]::WriteAllLines($path, $newLines, $utf8)
        Write-Host "Successfully restored automatic control in while(1)!"
    }
}
