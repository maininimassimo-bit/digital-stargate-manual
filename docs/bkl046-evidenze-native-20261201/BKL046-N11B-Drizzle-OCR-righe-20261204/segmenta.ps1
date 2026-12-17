param([string]$InputFolder,[string]$Folder,[string]$Report,[string]$CaseSha256,[string]$CaptureSha256)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
Import-Module -Name (Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Utility\Microsoft.PowerShell.Utility.psd1')
Import-Module -Name (Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Management\Microsoft.PowerShell.Management.psd1')
$base=Split-Path -Parent $env:DSG_OCR_SEGMENT_SCRIPT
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
using System.Collections.Generic;
using System.Drawing;
using System.Drawing.Imaging;
using System.IO;
public static class N11BVisualLineCrop {
    private static int Luma(Color c) {
        return (299*c.R + 587*c.G + 114*c.B) / 1000;
    }
    public static string[] Prepare(string source, string destination, bool binary) {
        using(var image=new Bitmap(source)) {
            int w=image.Width,h=image.Height;
            if(w<80 || w>1000 || h<30 || h>500) throw new InvalidOperationException("OCR_IMAGE_GEOMETRY");
            int[] corners={Luma(image.GetPixel(1,2)),Luma(image.GetPixel(w-2,2)),
                           Luma(image.GetPixel(1,h-2)),Luma(image.GetPixel(w-2,h-2))};
            Array.Sort(corners);
            int background=(corners[1]+corners[2])/2;
            if(background>60 && background<195) throw new InvalidOperationException("OCR_IMAGE_POLARITY");
            bool dark=background<=60;
            bool[,] marked=new bool[h,w];
            int[] counts=new int[h];
            for(int y=1;y<h;y++) for(int x=0;x<w;x++){
                int level=Luma(image.GetPixel(x,y));
                int difference=dark?level-background:background-level;
                if(difference>=72){marked[y,x]=true;counts[y]++;}
            }
            var paths=new List<string>();
            int scan=0;
            while(scan<h){
                while(scan<h && counts[scan]<3) scan++;
                if(scan>=h) break;
                int top=scan,bottom=scan;
                while(scan<h && scan-bottom<=2){
                    if(counts[scan]>=3) bottom=scan;
                    scan++;
                }
                int left=w,right=-1;
                for(int y=top;y<=bottom;y++) for(int x=0;x<w;x++)
                    if(marked[y,x]){left=Math.Min(left,x);right=Math.Max(right,x);}
                if(bottom-top+1<7 || right-left+1<45 || paths.Count>=16)
                    throw new InvalidOperationException("OCR_IMAGE_LINE_SHAPE");
                int scale=Math.Max(2,(int)Math.Ceiling(32.0/(bottom-top+1)));
                int pad=18;
                using(var output=new Bitmap((right-left+1)*scale+2*pad,(bottom-top+1)*scale+2*pad,
                                             PixelFormat.Format32bppRgb)){
                    using(var g=Graphics.FromImage(output)){
                        g.Clear(Color.White);
                        if(binary) {
                        for(int y=top;y<=bottom;y++) for(int x=left;x<=right;x++)
                            if(marked[y,x]) g.FillRectangle(Brushes.Black,pad+(x-left)*scale,pad+(y-top)*scale,scale,scale);
                        } else {
                            using(var natural=new Bitmap(right-left+1,bottom-top+1,PixelFormat.Format32bppRgb)){
                                for(int y=top;y<=bottom;y++) for(int x=left;x<=right;x++){
                                    int level=Luma(image.GetPixel(x,y));
                                    int normalized=dark ? 255-Math.Max(0,level-background)*255/(255-background)
                                                         : Math.Min(255,level*255/background);
                                    natural.SetPixel(x-left,y-top,Color.FromArgb(normalized,normalized,normalized));
                                }
                                g.InterpolationMode=System.Drawing.Drawing2D.InterpolationMode.HighQualityBicubic;
                                g.DrawImage(natural,pad,pad,natural.Width*scale,natural.Height*scale);
                            }
                        }
                    }
                    string name=Path.Combine(destination,"line-"+paths.Count+".png");
                    output.Save(name,ImageFormat.Png);
                    paths.Add(name);
                }
            }
            if(paths.Count==0) throw new InvalidOperationException("OCR_IMAGE_NO_LINES");
            return paths.ToArray();
        }
    }
}
"@
function Marker-Digits([string]$Line) {
    if($Line -cmatch '^DSG[ \t]+[0-9 \t]+$'){
        $digits=$Line.Substring(3) -replace '[ \t]',''
        if($digits -cmatch '^[0-9]{18}$'){return $digits}
    }
    return $null
}
$casePath=Join-Path $InputFolder 'casi.json'
$capturePath=Join-Path $InputFolder 'riscontro.json'
if((Get-FileHash -LiteralPath $casePath).Hash -cne $CaseSha256 -or
   (Get-FileHash -LiteralPath $capturePath).Hash -cne $CaptureSha256){throw 'OCR_ROI_SUITE_PIN'}
$cases=Get-Content -LiteralPath $casePath -Raw|ConvertFrom-Json
$reportPrior=Get-Content -LiteralPath $capturePath -Raw|ConvertFrom-Json
$priorCases=@($reportPrior.cases | Where-Object variant -ceq 'direct')
if($cases.Count -ne 30 -or $priorCases.Count -ne $cases.Count){throw 'OCR_ROI_SUITE_COUNT'}
$results=@()
for($i=0;$i -lt $cases.Count;$i++){
    $fixture=$cases[$i]
    $old=$priorCases[$i]
    if($fixture.label -cne $old.case -or $fixture.pixels -ne $old.pixels -or $fixture.dark -ne $old.dark){throw 'OCR_ROI_CASE_ORDER'}
    $sample='sample-{0:D2}' -f ($i+1)
    $image=Join-Path (Join-Path $InputFolder $sample) 'direct.png'
    if((Get-FileHash -LiteralPath $image).Hash -ine $old.imageSha256){throw 'OCR_ROI_IMAGE_PIN'}
    foreach($variant in 'binary','gray','rawParsed'){
    $directory=Join-Path $Folder ($sample+'-'+$variant)
    $null=New-Item -ItemType Directory -Path $directory
    $crops=if($variant -ceq 'rawParsed'){@($image)}else{@([N11BVisualLineCrop]::Prepare($image,$directory,$variant -ceq 'binary'))}
    $codes=@()
    $unreadable=0
    foreach($crop in $crops){
        $lines=@(Read-Bitmap $crop)
        if($variant -cne 'rawParsed' -and $lines.Count -ne 1){$unreadable++;continue}
        foreach($line in $lines){
            $code=Marker-Digits $line
            if($null -eq $code){$unreadable++;continue}
            $codes+=$code
        }
    }
    $expected=@($fixture.expected|ForEach-Object{Marker-Digits $_})
    if($expected.Count -ne 2){throw 'OCR_ROI_FIXTURE_EXPECTATION'}
    $accept=$unreadable -eq 0 -and $codes.Count -eq 2 -and ($codes -join '|') -ceq ($expected -join '|')
    $results += [ordered]@{
        variant=$variant;case=$fixture.label;dark=$fixture.dark;pixels=$fixture.pixels
        expectedPositive=$fixture.label -ceq 'positive';accepted=$accept
        originalAccepted=$old.accepted;cropCount=$crops.Count;unreadable=$unreadable
        imageSha256=$old.imageSha256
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
