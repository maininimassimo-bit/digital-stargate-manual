param([Parameter(Mandatory)][string]$Root,[Parameter(Mandatory)][string]$Report)
$ErrorActionPreference='Stop'
$post=Join-Path $Root 'BKL046-30Dor-A826-scipost-ingressi-20261205'
$archive=Join-Path $Root 'BKL046-30Dor-A826-scibasic-quattro-pose-20261205\base-scientifica'
$source=Join-Path $Root 'BKL046-30Dor-A826-OH-quattro-pose-20261205\riscontro-quattro-pose-complete.json'
$pin='488A951C269508148ACD8E1C7467D30886402D80E58E0003CE7F8A7F95F04CB5'
if((Get-FileHash -LiteralPath $source).Hash -cne $pin){throw 'Ricevuta scibasic difforme.'}
$receipt=Get-Content -LiteralPath $source -Raw | ConvertFrom-Json -AsHashtable -DateKind String
$poses=@(foreach($row in $receipt.rawPoses){
    $pose=$row.pose
    $path=Join-Path $post ('riscontro-pose-selezione-reale-{0:D2}.json' -f $pose)
    if((Get-FileHash -LiteralPath $path).Hash -ine $row.bindingSha256){throw "Selezione difforme per la posa $pose."}
    $selection=Get-Content -LiteralPath $path -Raw | ConvertFrom-Json -AsHashtable -DateKind String
    $stage=@($selection.stages | Where-Object stage -CEQ ($row.raw+'_pst'))
    if($stage.Count -ne 1 -or $stage[0].products.Count -ne 24 -or $selection.verifiedPoseSelection -ne $pose){
        throw "Copertura difforme per la posa $pose."
    }
    $bytes=[long]0
    foreach($ifu in 1..24){
        $folder=Join-Path $archive ('posa-{0:D2}\IFU-{1:D2}' -f $pose,$ifu)
        $name='PIXTABLE_OBJECT_0001-{0:D2}.fits' -f $ifu
        $expected=$stage[0].products[$name]
        $actual=Get-Item -LiteralPath (Join-Path $folder $name)
        $matches=@(Get-Content -LiteralPath (Join-Path $folder 'products.sha256') | Where-Object { $_ -ceq ($expected.sha256+'  '+$name) })
        if(!$expected -or $expected.arcfile -cne ($row.raw+'.fits') -or $expected.channel -cne ('CHAN{0:D2}' -f $ifu) -or
           $actual.PSIsContainer -or ($actual.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
           $actual.Length -ne $expected.bytes -or $matches.Count -ne 1){
            throw "Archivio non coerente per posa $pose IFU $ifu."
        }
        $bytes+=$actual.Length
    }
    [ordered]@{pose=$pose;ifu=24;bytes=$bytes;bindingSha256=$row.bindingSha256}
})
if($poses.Count -ne 4 -or ($poses.pose -join ',') -cne '1,2,3,4'){throw 'Sequenza pose difforme.'}
$result=[ordered]@{scienceReceiptSha256=$pin.ToLowerInvariant();poses=$poses;verifiedTables=96
                   check='Size, selected channel, recorded checksum and bound source receipt'
                   fitsBytesRehashed=$false;skyConvergenceVerified=$false;scipostStartedByCheck=$false}
$data=[Text.Encoding]::UTF8.GetBytes((($result | ConvertTo-Json -Depth 6)+[char]10))
$f=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$f.Write($data,0,$data.Length)}finally{$f.Dispose()}