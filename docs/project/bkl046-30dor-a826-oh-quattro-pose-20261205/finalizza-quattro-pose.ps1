param(
  [Parameter(Mandatory)][string]$Project,
  [Parameter(Mandatory)][string]$Python,
  [Parameter(Mandatory)][string]$Runtime,
  [Parameter(Mandatory)][string]$Serial
)
$ErrorActionPreference='Stop'
$science=Join-Path $Project 'BKL046-30Dor-A826-scibasic-quattro-pose-20261205'
$oh=Join-Path $Project 'BKL046-30Dor-A826-OH-quattro-pose-20261205'
$post=Join-Path $Project 'BKL046-30Dor-A826-scipost-ingressi-20261205'
function Assert-Hash([string]$Path,[string]$Expected) {
    $actual=(Get-FileHash -LiteralPath $Path).Hash
    if($actual -ine $Expected){throw "Impronta inattesa: $Path"}
}
$launch=Get-Content -LiteralPath "$science\avvio-calibrazione-base.json" -Raw | ConvertFrom-Json -DateKind String
$start=[datetimeoffset]::Parse($launch.createdUtc,[Globalization.CultureInfo]::InvariantCulture)
$deadline=[datetime]::UtcNow.AddMinutes(10)
while (!(Select-String -LiteralPath $Serial -Pattern 'DSG_SCIENCE_BASE_OK' -SimpleMatch -Quiet)){
    $process=Get-Process -Id $launch.pid -ErrorAction SilentlyContinue
    if(!$process -or [math]::Abs(($process.StartTime.ToUniversalTime()-$start.UtcDateTime).Ticks) -gt 100){
        throw 'Il processo originale è terminato prima della ricevuta terminale.'
    }
    if([datetime]::UtcNow -gt $deadline){throw 'Il processo originale è ancora in corso.'}
    Start-Sleep -Seconds 10
}
$collector=Join-Path $oh 'raccogli-confronto.ps1'
Assert-Hash $collector 'b72d6782412f77f39f1af9cf2ff1c5279da33295191edeb16d0b0cd08819a443'
& ([scriptblock]::Create([IO.File]::ReadAllText($collector))) -Project $Project -Python $Python -Runtime $Runtime -Serial $Serial
$static="$science\ingressi-statici.json"
$inventory="$post\inventario.json"
$bind="$post\lega-prodotti.py"
Assert-Hash $static '6a6bcb4e6172b19ed0c140c88a839d7571ae31eeDEb0c6aa93241fa9a09bd804'
Assert-Hash $inventory '1d3e5a75ddb2ad33289f9af151dcbf79a4707a2a74e5d3964bf52d148ca5626c'
Assert-Hash $bind 'd0c0189f7bad01e44fba8ca244e3ffe480565dfba16394c82e3cf4677051f831'
$four="$post\riscontro-pose-selezione-reale-04.json"
if(!(Test-Path -LiteralPath $four)){
    & $Python -I -S -B $bind $Runtime $four lot $inventory $static "$science\base-scientifica" --pose 4
    if($LASTEXITCODE -ne 0){throw 'Legame della quarta posa interrotto.'}
}
$expected=@(
    '6a2ead069e4411d989cb409558865134b04d306848a7e32d87a7335d73fafbd2',
    'aba2da6d804ee3133bbcba82c2a97f01a0b769d2a28e592e44b62749e6470836',
    '3ac8403c3501ea77d8f79e8d9d50ded2d40d32c5a518ad049354dd3f7dc277c0'
)
$branches=(Get-Content -LiteralPath $static -Raw|ConvertFrom-Json).orderedBranches
$poses=@(foreach($number in 1..4){
    $tag='{0:D2}' -f $number
    $path="$post\riscontro-pose-selezione-reale-$tag.json"
    if($number -le 3){Assert-Hash $path $expected[$number-1]}
    $data=Get-Content -LiteralPath $path -Raw|ConvertFrom-Json
    $stage=$data.stages[$number-1]
    if (($data.verifiedPoseSelection -join ',') -cne "$number" -or $stage.inputScanPerformed -ne $true -or
        @($stage.missingIfus).Count -ne 0 -or @($stage.products.PSObject.Properties).Count -ne 24){
        throw "Legame IFU incompleto per la posa $number."
    }
    foreach($ifu in 1..24){
        $label='{0:D2}' -f $ifu
        $name="PIXTABLE_OBJECT_0001-$label.fits"
        $record=$stage.products.$name
        $preserved="$science\base-scientifica\posa-$tag\IFU-$label\riscontro.json"
        $receipt=Get-Content -LiteralPath $preserved -Raw | ConvertFrom-Json
        if($record.arcfile -cne ($branches[$number-1].identifier+'.fits') -or
           $record.channel -cne "CHAN$label" -or $record.sha256 -cne $receipt.products.$name){
           throw "Identità o impronta di origine diversa per posa $number IFU $ifu."
        }
    }
    [ordered]@{pose=$number;raw=$branches[$number-1].identifier;ifuCount=24;bindingSha256=(Get-FileHash -LiteralPath $path).Hash.ToLowerInvariant()}
})
$rollup=Get-Content -LiteralPath "$oh\rollup-24-a.json" -Raw|ConvertFrom-Json
$support=Get-Content -LiteralPath "$oh\supporto-24-a.json" -Raw|ConvertFrom-Json
if (!$rollup.completeIfuCoverage -or !$support.completeIfuCoverage -or
    $rollup.ifus.Count -ne 24 -or $support.ifus.Count -ne 24){throw 'Confronto a quattro pose incompleto.'}
$result=[ordered]@{
    schema='BKL046_A826_COMPLETE_SCIENCE_BASE_RECEIPT_V1'
    rawPoses=$poses
    completeScibasicSlots=96
    ohRollupSha256=(Get-FileHash -LiteralPath "$oh\rollup-24-a.json").Hash.ToLowerInvariant()
    ohSupportSha256=(Get-FileHash -LiteralPath "$oh\supporto-24-a.json").Hash.ToLowerInvariant()
    terminalScienceMarkerObserved=$true
    physicalSkyModelVerified=$false
    scipostExecuted=$false
}
$path=Join-Path $oh 'riscontro-quattro-pose-complete.json'
$bytes=[Text.Encoding]::UTF8.GetBytes(($result|ConvertTo-Json -Depth 7)+[char]10)
if(Test-Path -LiteralPath $path){
    if([Convert]::ToBase64String([IO.File]::ReadAllBytes($path)) -cne [Convert]::ToBase64String($bytes)){
       throw 'Ricevuta finale diversa.'
    }
}else{
    $file=[IO.File]::Open($path,'CreateNew','Write','None')
    try{$file.Write($bytes,0,$bytes.Length)}finally{$file.Dispose()}
}
$result|ConvertTo-Json -Depth 7 -Compress
