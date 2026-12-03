# Script fix all 3 bugs in main.c
$filePath = "d:\HOANG\nckh\motor\Core\Src\main.c"
$lines = [System.Collections.ArrayList]([System.IO.File]::ReadAllLines($filePath, [System.Text.Encoding]::UTF8))

$changeCount = 0

# ============================================================
# BUG 1: Fix TIM2 Period: 999 -> 49  (line 448, 0-indexed = 447)
# ============================================================
for ($i = 440; $i -lt 460; $i++) {
    if ($lines[$i] -match "htim2\.Init\.Period = 999") {
        $lines[$i] = $lines[$i] -replace "Period = 999", "Period = 49"
        Write-Host "[FIX 1] Line $($i+1): Period 999 -> 49 (PWM 20kHz)"
        $changeCount++
        break
    }
}

# ============================================================
# BUG 2+3: Add ina219_ok variable after warning_flag (line 80)
# ============================================================
$insertIdx = -1
for ($i = 75; $i -lt 90; $i++) {
    if ($lines[$i] -match "uint8_t warning_flag") {
        # Check if ina219_ok already exists
        $alreadyExists = $false
        for ($j = $i; $j -lt $i+5; $j++) {
            if ($lines[$j] -match "ina219_ok") { $alreadyExists = $true; break }
        }
        if (-not $alreadyExists) {
            $insertIdx = $i + 1
        }
        break
    }
}
if ($insertIdx -gt 0) {
    # Also add lcd_ok
    $lines.Insert($insertIdx, "uint8_t ina219_ok    = 0;     /* 1 = INA219 ket noi OK */")
    $lines.Insert($insertIdx, "uint8_t lcd_ok       = 0;     /* 1 = LCD ket noi OK */")
    Write-Host "[FIX 2] Line $($insertIdx+1): Added lcd_ok and ina219_ok variables"
    $changeCount++
}

# ============================================================
# BUG 2: Wrap LCD_Init and INA219_Init with I2C device ready check
# Find and replace the LCD_Init block (around line 277+offset)
# ============================================================
# After inserting 2 lines above, all line indices shifted by 2
$offset = 2

# Find LCD_Init line
for ($i = 270 + $offset; $i -lt 300 + $offset; $i++) {
    if ($lines[$i] -match "if \(LCD_Init\(\)\)") {
        # Replace the LCD block: find the closing brace
        # Current: if (LCD_Init()) { ... }
        # Replace with: if (HAL_I2C_IsDeviceReady(...)) { lcd_ok=1; if(LCD_Init()) { ... } }
        
        # Find the closing } of the LCD_Init if block
        $braceCount = 0
        $startLine = $i
        $endLine = $i
        for ($j = $i; $j -lt $i + 10; $j++) {
            if ($lines[$j] -match '\{') { $braceCount++ }
            if ($lines[$j] -match '\}') { 
                $braceCount--
                if ($braceCount -eq 0) { $endLine = $j; break }
            }
        }
        
        # Remove old LCD block
        $oldBlock = @()
        for ($j = $startLine; $j -le $endLine; $j++) {
            $oldBlock += $lines[$startLine]
            $lines.RemoveAt($startLine)
        }
        
        # Insert new LCD block with I2C check
        $newLcdBlock = @(
            "  /* Kiem tra LCD co ket noi khong truoc khi init */",
            "  if (HAL_I2C_IsDeviceReady(&hi2c1, 0x27 << 1, 3, 100) == HAL_OK) {",
            "      lcd_ok = 1;",
            "      if (LCD_Init()) {",
            "          LCD_Clear();",
            "          LCD_SetCursor(0, 0);",
            '          LCD_Print("System Starting ");',
            "          HAL_Delay(1000);",
            "          LCD_Clear();",
            "      }",
            "  }"
        )
        
        for ($k = 0; $k -lt $newLcdBlock.Count; $k++) {
            $lines.Insert($startLine + $k, $newLcdBlock[$k])
        }
        
        $lcdDelta = $newLcdBlock.Count - $oldBlock.Count
        Write-Host "[FIX 3] Line $($startLine+1): Wrapped LCD_Init with I2C device ready check"
        $changeCount++
        break
    }
}

# Find INA219_Init line (re-scan after LCD changes)
for ($i = 280; $i -lt 310; $i++) {
    if ($i -ge $lines.Count) { break }
    if ($lines[$i] -match "if \(INA219_Init") {
        # Find the closing } of the INA219 if block
        $braceCount = 0
        $startLine = $i
        $endLine = $i
        for ($j = $i; $j -lt $i + 10; $j++) {
            if ($j -ge $lines.Count) { break }
            if ($lines[$j] -match '\{') { $braceCount++ }
            if ($lines[$j] -match '\}') { 
                $braceCount--
                if ($braceCount -eq 0) { $endLine = $j; break }
            }
        }
        
        # Remove old INA219 block
        for ($j = $startLine; $j -le $endLine; $j++) {
            $lines.RemoveAt($startLine)
        }
        
        # Insert new INA219 block with I2C check
        $newInaBlock = @(
            "  /* Kiem tra INA219 co ket noi khong truoc khi init */",
            "  if (HAL_I2C_IsDeviceReady(&hi2c1, 0x40 << 1, 3, 100) == HAL_OK) {",
            "      if (INA219_Init(&hi2c1) == HAL_OK) {",
            "          ina219_ok = 1;",
            "      }",
            "  }",
            "  if (!ina219_ok) {",
            "      /* INA219 khong ket noi - hien thi canh bao */",
            "      if (lcd_ok) {",
            "          LCD_SetCursor(0, 0);",
            '          LCD_Print("INA219 NOT FOUND");',
            "          HAL_Delay(2000);",
            "          LCD_Clear();",
            "      }",
            "  }"
        )
        
        for ($k = 0; $k -lt $newInaBlock.Count; $k++) {
            $lines.Insert($startLine + $k, $newInaBlock[$k])
        }
        
        Write-Host "[FIX 4] Line $($startLine+1): Wrapped INA219_Init with I2C device ready check"
        $changeCount++
        break
    }
}

# ============================================================
# BUG 3: Add ina219_ok check in Read_INA219 and Check_Protection
# ============================================================

# Fix Read_INA219: add early return if ina219 not connected
for ($i = 150; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match "^void Read_INA219\(void\)") {
        # Find the opening { on next lines
        for ($j = $i; $j -lt $i + 5; $j++) {
            if ($lines[$j] -match '^\{') {
                # Insert after opening brace
                $lines.Insert($j + 1, "    /* Khong doc neu INA219 khong ket noi */")
                $lines.Insert($j + 2, "    if (!ina219_ok) { voltage_V = 0; current_mA = 0; power_mW = 0; return; }")
                $lines.Insert($j + 3, "")
                Write-Host "[FIX 5] Line $($j+2): Added ina219_ok guard in Read_INA219"
                $changeCount++
                break
            }
        }
        break
    }
}

# Fix Check_Protection: add early return if ina219 not connected
for ($i = 170; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match "^void Check_Protection\(void\)") {
        for ($j = $i; $j -lt $i + 5; $j++) {
            if ($lines[$j] -match '^\{') {
                $lines.Insert($j + 1, "    /* Khong kiem tra bao ve neu INA219 khong ket noi */")
                $lines.Insert($j + 2, "    if (!ina219_ok) { critical_flag = 0; warning_flag = 0; return; }")
                $lines.Insert($j + 3, "")
                Write-Host "[FIX 6] Line $($j+2): Added ina219_ok guard in Check_Protection"
                $changeCount++
                break
            }
        }
        break
    }
}

# Fix Update_LCD: add lcd_ok check
for ($i = 190; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match "^void Update_LCD\(void\)") {
        for ($j = $i; $j -lt $i + 5; $j++) {
            if ($lines[$j] -match '^\{') {
                $lines.Insert($j + 1, "    if (!lcd_ok) return;  /* LCD khong ket noi */")
                $lines.Insert($j + 2, "")
                Write-Host "[FIX 7] Line $($j+2): Added lcd_ok guard in Update_LCD"
                $changeCount++
                break
            }
        }
        break
    }
}

# Write the fixed file
[System.IO.File]::WriteAllLines($filePath, $lines.ToArray(), [System.Text.Encoding]::UTF8)
Write-Host ""
Write-Host "========================================="
Write-Host "DONE! Da sua $changeCount loi trong main.c"
Write-Host "File backup: Core\Src\main.c.bak"
Write-Host "========================================="
