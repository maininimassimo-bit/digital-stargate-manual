param(
    [Parameter(Mandatory)][string]$Project,
    [Parameter(Mandatory)][string]$Destination,
    [Parameter(Mandatory)][string]$Python,
    [Parameter(Mandatory)][string]$Runtime
)
$ErrorActionPreference='Stop'
$reader=Join-Path $Project 'BKL046-30Dor-A826-OH-pixtable-appaiate-20261205\confronta-oh-pixtable.py'
if((Get-FileHash -LiteralPath $reader).Hash -cne '7A773CE03ACF5F636F2539BE8AD3C3BFEA8EDC2703F36018F25AAF532542E0CB'){
    throw 'Lettore dei FITS difforme.'
}
$null=Get-Item -LiteralPath (Join-Path $Destination 'protocollo.json')
$reports=Join-Path $Destination 'ifu'
$null=New-Item -ItemType Directory -Path $reports -ErrorAction Stop
foreach($ifu in 1..24){
    $path=Join-Path $reports ('IFU-{0:D2}.json' -f $ifu)
    & $Python -I -S -B $reader $Project $Runtime $path --ifu $ifu --poses 1 2 3 --common | Out-Null
    if($LASTEXITCODE -ne 0){throw "Verifica IFU $ifu interrotta."}
    "IFU $ifu verificato sul gruppo cielo e tre pose"
}
& $Python -I -S -B (Join-Path $Destination 'sintetizza.py') $reports (Join-Path $Destination 'riscontro.json')
if($LASTEXITCODE -ne 0){throw 'Sintesi interrotta.'}
