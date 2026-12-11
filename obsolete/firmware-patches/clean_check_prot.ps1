$path = "d:\HOANG\nckh\motor\Core\Src\main.c"
$utf8 = New-Object System.Text.UTF8Encoding($false)
$lines = [System.IO.File]::ReadAllLines($path, $utf8)

$newLines = @()
$skip = $false

for ($i = 0; $i -lt $lines.Length; $i++) {
    if ($lines[$i] -match "TAM TAT BAO VE DE DEBUG") {
        $skip = $true
        $newLines += "    /* Da khoi phuc bao ve tu dong */"
        continue
    }
    if ($skip) {
        if ($lines[$i] -match "return;\s*/\*\s*TAM TAT") {
            $skip = $false
            continue
        }
        continue
    }
    $newLines += $lines[$i]
}

[System.IO.File]::WriteAllLines($path, $newLines, $utf8)
Write-Host "Cleaned Check_Protection debug return!"
