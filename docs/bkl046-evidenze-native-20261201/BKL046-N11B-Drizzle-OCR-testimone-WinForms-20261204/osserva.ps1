param([string]$FixtureFolder,[string]$CaseFile,[string]$Report,[int]$FixturePid)
$ErrorActionPreference='Stop'
Import-Module -Name (Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Utility\Microsoft.PowerShell.Utility.psd1')
Import-Module -Name (Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Management\Microsoft.PowerShell.Management.psd1')
$ProgressPreference='SilentlyContinue'
$base=Split-Path -Parent $env:DSG_OCR_OBSERVER
$prior=Join-Path (Split-Path -Parent $base) 'BKL046-N11B-Drizzle-OCR-locale-20261204\collauda.ps1'
if((Get-FileHash -LiteralPath $prior).Hash -cne '117F1F914676C922BB24B1C388A17EB3F86798C15C99116575CD6E8B47B7DE45'){throw 'OCR_ROI_PRIOR_PIN'}
$text=[IO.File]::ReadAllText($prior)
$first=$text.IndexOf('Add-Type -AssemblyName System.Drawing',[StringComparison]::Ordinal)
$last=$text.IndexOf('function New-TextImage',[StringComparison]::Ordinal)
if($first -lt 0 -or $last -le $first){throw 'OCR_ROI_PRIOR_BOUNDARY'}
. ([ScriptBlock]::Create($text.Substring($first,$last-$first)))
$engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new('it-IT'))
if($null -eq $engine){throw 'OCR_ROI_PROFILE'}
Add-Type -ReferencedAssemblies System.Drawing -TypeDefinition @"
using System;
using System.Drawing;
using System.Drawing.Imaging;
using System.Runtime.InteropServices;
public static class N11BVisualFixtureCapture {
    [StructLayout(LayoutKind.Sequential)] private struct Rect { public int Left,Top,Right,Bottom; }
    [DllImport("user32.dll")] private static extern bool GetClientRect(IntPtr h, out Rect r);
    [DllImport("user32.dll")] private static extern uint GetWindowThreadProcessId(IntPtr h, out uint pid);
    [DllImport("user32.dll")] private static extern bool PrintWindow(IntPtr h, IntPtr dc, uint flags);
    public static void Read(IntPtr h, uint expected, string file, string twice) {
        uint owner;
        Rect r;
        if(GetWindowThreadProcessId(h,out owner)==0 || owner!=expected || !GetClientRect(h,out r)
           || r.Right<=0 || r.Right>1000 || r.Bottom<=0 || r.Bottom>500)
            throw new InvalidOperationException("OCR_FIXTURE_WINDOW_IDENTITY");
        using(var bmp=new Bitmap(r.Right,r.Bottom,PixelFormat.Format32bppRgb)) {
            using(var g=Graphics.FromImage(bmp)) {
                IntPtr dc=g.GetHdc();
                try { if(!PrintWindow(h,dc,3)) throw new InvalidOperationException("OCR_FIXTURE_PRINT_WINDOW"); }
                finally { g.ReleaseHdc(dc); }
            }
            if(GetWindowThreadProcessId(h,out owner)==0 || owner!=expected)
                throw new InvalidOperationException("OCR_FIXTURE_WINDOW_CHANGED");
            bmp.Save(file,ImageFormat.Png);
            using(var large=new Bitmap(bmp.Width*2,bmp.Height*2,PixelFormat.Format32bppRgb))
            using(var graphics=Graphics.FromImage(large)) {
                graphics.InterpolationMode=System.Drawing.Drawing2D.InterpolationMode.HighQualityBicubic;
                graphics.DrawImage(bmp,0,0,large.Width,large.Height);
                large.Save(twice,ImageFormat.Png);
            }
        }
    }
}
"@
$cases=Get-Content -LiteralPath $CaseFile -Raw|ConvertFrom-Json
$results=@()
$index=0
foreach($fixture in $cases){
    $index++
    $directory=Join-Path $FixtureFolder ('sample-{0:D2}' -f $index)
    $null=New-Item -ItemType Directory -Path $directory
    $ready=Join-Path $FixtureFolder ('ready-{0}.txt' -f $index)
    $pending=Join-Path $FixtureFolder ('input-{0}.tmp' -f $index)
    $inputFile=Join-Path $FixtureFolder ('input-{0}.json' -f $index)
    $fixture|ConvertTo-Json -Compress|Set-Content -LiteralPath $pending -Encoding ascii
    [IO.File]::Move($pending,$inputFile)
    $bound=[DateTime]::UtcNow.AddSeconds(10)
    do {
        $process=Get-Process -Id $FixturePid -ErrorAction Stop
        if(Test-Path -LiteralPath $ready){
            $handle=[long](Get-Content -LiteralPath $ready -Raw)
            if($handle -gt 0){break}
        }
        Start-Sleep -Milliseconds 50
    } while([DateTime]::UtcNow -lt $bound)
    if(-not(Test-Path -LiteralPath $ready) -or $handle -le 0){throw 'OCR_FIXTURE_NOT_READY'}
    $file=Join-Path $directory 'direct.png'
    $twice=Join-Path $directory 'twice.png'
    [N11BVisualFixtureCapture]::Read([IntPtr]$handle,[uint32]$FixturePid,$file,$twice)
    foreach($variant in @(@('direct',$file),@('twice',$twice))){
        $lines=@(Read-Bitmap $variant[1])
        $valid=@($lines|Where-Object {$_ -cmatch '^DSG [0-9]{6} [0-9]{6} [0-9]{6}$'})
        $exact=($valid -join [char]10) -ceq ($fixture.expected -join [char]10)
        $results += [ordered]@{
            case=$fixture.label;dark=$fixture.dark;pixels=$fixture.pixels
            variant=$variant[0];accepted=$exact;expectedPositive=$fixture.label -ceq 'positive'
            recognizedCodes=$valid.Count;imageSha256=(Get-FileHash -LiteralPath $variant[1]).Hash.ToLowerInvariant()
        }
    }
}
$out=[ordered]@{language=$engine.RecognizerLanguage.LanguageTag;cases=$results;ownFixtureOnly=$true;nativePixInsightExecuted=$false}
$json=$out|ConvertTo-Json -Depth 7
$fs=[IO.File]::Open($Report,[IO.FileMode]::CreateNew,[IO.FileAccess]::Write,[IO.FileShare]::None)
try {
    $bytes=[Text.Encoding]::UTF8.GetBytes($json+[Environment]::NewLine)
    $fs.Write($bytes,0,$bytes.Length)
} finally {$fs.Dispose()}
