param([string]$Scratch)
$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
Add-Type -AssemblyName System.Drawing
Add-Type -AssemblyName System.Runtime.WindowsRuntime
[void][Windows.Storage.StorageFile,Windows.Storage,ContentType=WindowsRuntime]
[void][Windows.Storage.Streams.IRandomAccessStream,Windows.Storage.Streams,ContentType=WindowsRuntime]
[void][Windows.Graphics.Imaging.BitmapDecoder,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
[void][Windows.Graphics.Imaging.SoftwareBitmap,Windows.Graphics.Imaging,ContentType=WindowsRuntime]
[void][Windows.Media.Ocr.OcrEngine,Windows.Foundation,ContentType=WindowsRuntime]
[void][Windows.Media.Ocr.OcrResult,Windows.Foundation,ContentType=WindowsRuntime]
[void][Windows.Globalization.Language,Windows.Foundation,ContentType=WindowsRuntime]

$waitGeneric = @([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
    $_.Name -eq 'AsTask' -and $_.IsGenericMethodDefinition -and
    $_.GetParameters().Length -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation' + [char]96 + '1'
})
if ($waitGeneric.Count -ne 1) { throw 'WinRT await method ambiguous.' }

function Resolve-Operation($Operation, [type]$ResultType) {
    $method = $waitGeneric[0].MakeGenericMethod($ResultType)
    $task = $method.Invoke($null, @($Operation))
    if (!$task.Wait(8000)) { throw 'WinRT timeout.' }
    $task.Result
}

function Read-Bitmap($Path) {
    $file = Resolve-Operation ([Windows.Storage.StorageFile]::GetFileFromPathAsync($Path)) ([Windows.Storage.StorageFile])
    $stream = Resolve-Operation ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    try {
        $decoder = Resolve-Operation ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $bitmap = Resolve-Operation ($decoder.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        try {
            $result = Resolve-Operation ($engine.RecognizeAsync($bitmap)) ([Windows.Media.Ocr.OcrResult])
            @($result.Lines | ForEach-Object { $_.Text })
        } finally { $bitmap.Dispose() }
    } finally { $stream.Dispose() }
}

function New-TextImage([string[]]$Lines, [int]$Size, [bool]$Dark, [string]$Path) {
    $bitmap = [Drawing.Bitmap]::new(2600, 340)
    $graphics = [Drawing.Graphics]::FromImage($bitmap)
    $font = [Drawing.Font]::new('Consolas', $Size, [Drawing.FontStyle]::Regular, [Drawing.GraphicsUnit]::Pixel)
    try {
        $graphics.TextRenderingHint = [Drawing.Text.TextRenderingHint]::AntiAliasGridFit
        $background = if ($Dark) { [Drawing.Color]::FromArgb(30, 30, 30) } else { [Drawing.Color]::White }
        $foreground = if ($Dark) { [Drawing.Brushes]::White } else { [Drawing.Brushes]::Black }
        $graphics.Clear($background)
        $y = 24
        foreach ($line in $Lines) {
            $width = $graphics.MeasureString($line, $font).Width
            if ($width + 48 -gt $bitmap.Width) { throw 'Fixture clips text.' }
            $graphics.DrawString($line, $font, $foreground, [single]24, [single]$y)
            $y += 36
        }
        $bitmap.Save($Path, [Drawing.Imaging.ImageFormat]::Png)
    } finally {
        $font.Dispose()
        $graphics.Dispose()
        $bitmap.Dispose()
    }
}

$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('it-IT'))
if ($null -eq $engine -or [Windows.Media.Ocr.OcrEngine]::MaxImageDimension -lt 2600) { throw 'OCR profile unavailable.' }
$reservation = 'c8715644-b8ae-4d18-823d-317e01801971'
$entry = '13453185fd4acfbc8211071fe380716c584bb27fc516930cb800ad14767192dc'
$receipt = '43cceedf6974d5d2f7170ca56cd46fb1d92934655f2064bffb89a90bf82ae094'
$plain = @("DSG_N11B_WAIT $reservation $entry", "DSG_N11B_DONE $reservation $entry $receipt")
$code = @('DSG 738429 279486 823794', 'DSG 438952 796823 657294')
$cases = @(
    @{label='full'; lines=$plain; expected=$plain}
    @{label='visual_code'; lines=$code; expected=$code}
    @{label='foreign_visual_code'; lines=@($code[0], 'DSG 438952 796823 657295'); expected=$code}
    @{label='missing_visual_code'; lines=@($code[0]); expected=$code}
)
$rows = @(
    $index = 0
    foreach ($size in 14,18,22) {
        foreach ($dark in $false,$true) {
            foreach ($case in $cases) {
                $image = Join-Path $Scratch ('image-{0}.png' -f $index)
                $index++
                New-TextImage $case.lines $size $dark $image
                $lines = @(Read-Bitmap $image)
                [pscustomobject]@{
                    case = $case.label
                    pixels = $size
                    dark = $dark
                    exact = ($lines -join [char]10) -ceq ($case.expected -join [char]10)
                    readLines = $lines.Count
                    imageSha256 = (Get-FileHash -LiteralPath $image).Hash.ToLowerInvariant()
                }
            }
        }
    }
)
[pscustomobject]@{language=$engine.RecognizerLanguage.LanguageTag; cases=$rows; nativePixInsightExecuted=$false; screenCaptured=$false} | ConvertTo-Json -Depth 6
