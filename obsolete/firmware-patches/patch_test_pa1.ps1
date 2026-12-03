# Script patch main.c - Test PA1
$filePath = "d:\HOANG\nckh\motor\Core\Src\main.c"
$lines = [System.IO.File]::ReadAllLines($filePath, [System.Text.Encoding]::UTF8)

# Find line numbers (0-indexed)
$beginIdx2 = -1
$endIdx2 = -1
$beginWhile = -1
$endCode3 = -1

for ($i = 0; $i -lt $lines.Count; $i++) {
    if ($lines[$i] -match "USER CODE BEGIN 2") { $beginIdx2 = $i }
    if ($lines[$i] -match "USER CODE END 2") { $endIdx2 = $i }
    if ($lines[$i] -match "USER CODE BEGIN WHILE") { $beginWhile = $i }
    if ($lines[$i] -match "USER CODE END 3") { $endCode3 = $i }
}

Write-Host "Found: BEGIN2=$($beginIdx2+1), END2=$($endIdx2+1), WHILE=$($beginWhile+1), END3=$($endCode3+1)"

if ($beginIdx2 -lt 0 -or $endIdx2 -lt 0 -or $beginWhile -lt 0 -or $endCode3 -lt 0) {
    Write-Host "ERROR: Could not find all markers!"
    exit 1
}

# Build new content
$newLines = [System.Collections.ArrayList]::new()

# Part 1: Everything before USER CODE BEGIN 2 (inclusive)
for ($i = 0; $i -le $beginIdx2; $i++) {
    [void]$newLines.Add($lines[$i])
}

# Part 2: New test code for USER CODE BEGIN 2 section
$testInit = @"

  /* ====================================================================
   * *** BAI TEST KIEM TRA CHAN PA1 ***
   * Cau hinh PA1 thanh GPIO Output va nhap nhay moi giay.
   * Dung dong ho van nang do PA1:
   *   - Nhay 0V <-> 3.3V moi giay => PA1 CON SONG
   *   - Luon 0V                   => PA1 DA CHET
   * ==================================================================== */

  /* Tat TIM2 de giai phong PA1 khoi che do AF */
  HAL_TIM_PWM_Stop(&htim2, TIM_CHANNEL_2);

  /* Cau hinh lai PA1 thanh GPIO_Output Push-Pull */
  {
      GPIO_InitTypeDef GPIO_InitStruct = {0};
      GPIO_InitStruct.Pin   = GPIO_PIN_1;
      GPIO_InitStruct.Mode  = GPIO_MODE_OUTPUT_PP;
      GPIO_InitStruct.Pull  = GPIO_NOPULL;
      GPIO_InitStruct.Speed = GPIO_SPEED_FREQ_LOW;
      HAL_GPIO_Init(GPIOA, &GPIO_InitStruct);
  }

  /* Dat PA1 = HIGH ngay de xac nhan cau hinh OK */
  HAL_GPIO_WritePin(GPIOA, GPIO_PIN_1, GPIO_PIN_SET);
  HAL_Delay(500);

  /*--- CODE CU (da comment lai, xoa comment sau khi test xong) ---
  HAL_TIM_PWM_Start(&htim2, TIM_CHANNEL_2);
  HAL_TIM_Encoder_Start(&htim3, TIM_CHANNEL_ALL);
  __HAL_TIM_SET_COUNTER(&htim3, 0);
  encoder_last = 0;
  Motor_Stop();
  if (LCD_Init()) {
      LCD_Clear();
      LCD_SetCursor(0, 0);
      LCD_Print("System Starting ");
      HAL_Delay(1000);
      LCD_Clear();
  }
  if (INA219_Init(&hi2c1) != HAL_OK) {
      LCD_SetCursor(0, 0);
      LCD_Print("INA219 FAIL!    ");
      HAL_Delay(2000);
  }
  HAL_Delay(500);
  ---END CODE CU--- */

"@

foreach ($line in $testInit.Split("`n")) {
    [void]$newLines.Add($line)
}

# Part 3: USER CODE END 2
[void]$newLines.Add($lines[$endIdx2])

# Part 4: Lines between END 2 and BEGIN WHILE (blank + "Infinite loop" comment)
for ($i = $endIdx2 + 1; $i -le $beginWhile; $i++) {
    [void]$newLines.Add($lines[$i])
}

# Part 5: New while loop with test code
$testWhile = @"
  while (1)
  {
    /* *** TEST PA1: Nhap nhay moi giay *** */
    HAL_GPIO_TogglePin(GPIOA, GPIO_PIN_1);
    HAL_Delay(1000);

    /* USER CODE END WHILE */

    /* USER CODE BEGIN 3 */
  }
  /* USER CODE END 3 */
"@

foreach ($line in $testWhile.Split("`n")) {
    [void]$newLines.Add($line)
}

# Part 6: Everything after USER CODE END 3
for ($i = $endCode3 + 1; $i -lt $lines.Count; $i++) {
    [void]$newLines.Add($lines[$i])
}

# Write file
[System.IO.File]::WriteAllLines($filePath, $newLines.ToArray(), [System.Text.Encoding]::UTF8)
Write-Host "DONE! main.c da duoc patch thanh code test PA1."
Write-Host "File backup: Core\Src\main.c.bak"
