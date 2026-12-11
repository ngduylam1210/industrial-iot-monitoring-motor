$path = "d:\HOANG\nckh\motor\Core\Src\main.c"
$utf8 = New-Object System.Text.UTF8Encoding($false)
$lines = [System.IO.File]::ReadAllLines($path, $utf8)

# Find while (1) line index
$whileIndex = -1
for ($i = 0; $i -lt $lines.Length; $i++) {
    if ($lines[$i] -match "while\s*\(\s*1\s*\)") {
        $whileIndex = $i
        break
    }
}

if ($whileIndex -ge 0) {
    Write-Host "Found while(1) at line $($whileIndex + 1)"
    
    # We will build the new while(1) section
    $newContent = @()
    for ($i = 0; $i -le $whileIndex; $i++) {
        $newContent += $lines[$i]
    }
    
    # Add open brace if present
    $startLoop = $whileIndex + 1
    if ($lines[$startLoop] -match "\{") {
        $newContent += "  {"
        $startLoop++
    }
    
    # Insert test code
    $newContent += "      // Ep bam xung 50% (Ky vong do duoc ~ 1.65V) - TEST USER"
    $newContent += "      __HAL_TIM_SET_COMPARE(&htim2, TIM_CHANNEL_2, 500);"
    $newContent += "      "
    $newContent += "      // Khoi dong chieu thuan (PB0 = 0)"
    $newContent += "      HAL_GPIO_WritePin(motor_dir_GPIO_Port, motor_dir_Pin, GPIO_PIN_RESET);"
    $newContent += "      "
    $newContent += "      /* ... Cac lenh do cam bien va hien thi gia nguyen ... */"
    $newContent += "      HAL_Delay(SAMPLE_PERIOD_MS);"
    $newContent += "      Read_Encoder();"
    $newContent += "      Read_INA219();"
    $newContent += "      Check_Protection();"
    $newContent += "      Update_LCD();"

    # Find the end of while loop (USER CODE END WHILE or closing brace before main ends)
    $endLoop = -1
    for ($j = $startLoop; $j -lt $lines.Length; $j++) {
        if ($lines[$j] -match "USER CODE END WHILE") {
            $endLoop = $j
            break
        }
    }

    if ($endLoop -gt 0) {
        for ($k = $endLoop; $k -lt $lines.Length; $k++) {
            $newContent += $lines[$k]
        }
        [System.IO.File]::WriteAllLines($path, $newContent, $utf8)
        Write-Host "Successfully updated main.c with user test snippet!"
    } else {
        Write-Host "Could not find USER CODE END WHILE marker"
    }
} else {
    Write-Host "Could not find while (1)"
}
