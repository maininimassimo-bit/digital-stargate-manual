param([string]$Scratch)
$ErrorActionPreference='Stop'
if(-not (Test-Path -LiteralPath $Scratch -PathType Container)){throw 'Cartella di prova assente'}
$prior=Join-Path (Split-Path -Parent $PSScriptRoot) 'BKL046-N11B-Drizzle-OCR-locale-20261204\collauda.ps1'
if((Get-FileHash -LiteralPath $prior).Hash -ine '117F1F914676C922BB24B1C388A17EB3F86798C15C99116575CD6E8B47B7DE45'){throw 'Benchmark difforme'}
$py='C:\Program Files\DSG-MARS-PJSR-1719-Control\runtime\python\python.exe'
$vector=@"
import runpy, sys
derive=runpy.run_path(sys.argv[1])["derive"]
reservation="c8715644-b8ae-4d18-823d-317e01801971"
entry="13453185fd4acfbc8211071fe380716c584bb27fc516930cb800ad14767192dc"
for byte in ("1","2","3"):
    print(derive(reservation,entry,byte*64))
"@
$codes=@($vector|& $py -I -S -B - (Join-Path $PSScriptRoot 'codice.py'))
if($LASTEXITCODE -ne 0 -or $codes.Count -ne 3 -or @($codes|Where-Object {$_ -cnotmatch '^DSG [0-9]{6} [0-9]{6} [0-9]{6}$'}).Count){throw 'Vettori difformi'}
$source=[IO.File]::ReadAllText($prior)
$seed='''DSG 738429 279486 823794'', ''DSG 438952 796823 657294'''
if(!$source.Contains($seed)){throw 'Benchmark senza vettori attesi'}
$source=$source.Replace($seed, ("'{0}', '{1}'" -f $codes[0],$codes[1]))
$source=$source.Replace("'DSG 438952 796823 657295'", ("'{0}'" -f $codes[2]))
$child='C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
$path=$Scratch.Replace("'","''")
$command = "& {" + [char]10 + $source + [char]10 + "} '" + $path + "'"
$encoded = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($command))
$result=& $child -NoProfile -NonInteractive -EncodedCommand $encoded
if($LASTEXITCODE -ne 0){throw 'Collaudo OCR fallito'}
$result
