param(
    [Parameter(Mandatory)][string]$ReplicaPath,
    [Parameter(Mandatory)][string]$ReportPath
)
$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ine 'DSG-SHARED'){throw 'La replica richiede DSG-Shared.'}
if(Test-Path -LiteralPath $ReportPath){throw 'Il rapporto richiesto esiste gia.'}
$py='C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
& $py -I -S -B (Join-Path $PSScriptRoot prepara.py) $ReplicaPath
if($LASTEXITCODE){throw 'Preparazione della replica fallita.'}
$arguments=@(
    (Join-Path $ReplicaPath 'collauda.py')
    'O:\'
    'K:\DigitalStarGate\pixinsight-coordination-20261114-r1'
    '--test'
    'O:\BKL046-MARS-DECam-Gaia-parent-R4-v1\guardian.py'
    'O:\'
    (Get-Command node.exe).Source
    'O:\BKL046-ACS-WFC-runtime-7.2.0'
    'O:\BKL046-MARS-DECam-custodia-pre-MGC-20261203\custodia_output.py'
    'O:\BKL046-MARS-DECam-Gaia-custodia-v1\custodia_gaia.py'
    $ReplicaPath
)
$result=& $py -I -S -B @arguments
if($LASTEXITCODE){throw 'Collaudo R4 in replica fallito.'}
$bytes=[Text.Encoding]::UTF8.GetBytes(($result -join [char]10)+[char]10)
$stream=[IO.File]::Open($ReportPath,'CreateNew','Write','None')
try{$stream.Write($bytes,0,$bytes.Length)}finally{$stream.Dispose()}
