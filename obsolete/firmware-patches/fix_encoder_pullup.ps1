# 1. Update stm32f1xx_hal_msp.c (Enable GPIO_PULLUP for PA6/PA7 Encoder pins)
$mspPath = "d:\HOANG\nckh\motor\Core\Src\stm32f1xx_hal_msp.c"
$utf8 = New-Object System.Text.UTF8Encoding($false)
$mspContent = [System.IO.File]::ReadAllText($mspPath, $utf8)

if ($mspContent.Contains("GPIO_InitStruct.Pull = GPIO_NOPULL;")) {
    # Replace NOPULL with PULLUP inside HAL_TIM_Encoder_MspInit
    $mspContent = $mspContent.Replace("GPIO_InitStruct.Pull = GPIO_NOPULL;", "GPIO_InitStruct.Pull = GPIO_PULLUP;")
    [System.IO.File]::WriteAllText($mspPath, $mspContent, $utf8)
    Write-Host "Updated stm32f1xx_hal_msp.c: Enabled GPIO_PULLUP for PA6/PA7!"
} else {
    Write-Host "GPIO_PULLUP already set or pattern not found in stm32f1xx_hal_msp.c"
}

# 2. Update main.c (Enable TI12 quadrature x4 decoding for Encoder)
$mainPath = "d:\HOANG\nckh\motor\Core\Src\main.c"
$mainContent = [System.IO.File]::ReadAllText($mainPath, $utf8)

if ($mainContent.Contains("sConfig.EncoderMode = TIM_ENCODERMODE_TI1;")) {
    $mainContent = $mainContent.Replace("sConfig.EncoderMode = TIM_ENCODERMODE_TI1;", "sConfig.EncoderMode = TIM_ENCODERMODE_TI12;")
    [System.IO.File]::WriteAllText($mainPath, $mainContent, $utf8)
    Write-Host "Updated main.c: Set EncoderMode to TIM_ENCODERMODE_TI12 (x4 decoding)!"
} else {
    Write-Host "TIM_ENCODERMODE_TI12 already set or pattern not found in main.c"
}
