param([Parameter(Mandatory)][string]$Report)
$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$work='\\172.30.246.1\DSG-K-Work$'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='1c900c1565dbcbcf92bf6bfaf3f8be73452c28fb'
function Read-Verified([string]$Remote,[string]$Local) {
    $request='repos/{0}/contents/{1}?ref={2}' -f $repo,$Remote,$tip
    $reply=gh api $request | ConvertFrom-Json
    if($LASTEXITCODE -ne 0 -or $reply.encoding -ne 'base64'){throw "Lettura GitHub fallita per $Remote"}
    $bytes=[IO.File]::ReadAllBytes($Local)
    if(($reply.content -replace '\s','') -cne [Convert]::ToBase64String($bytes)){throw "Byte diversi per $Remote"}
    [pscustomobject]@{
        Record=[ordered]@{path=$Remote;gitBlob=$reply.sha;length=$bytes.Length
            sha256=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($bytes)).ToLowerInvariant()}
        Body=([Text.Encoding]::UTF8.GetString($bytes)|ConvertFrom-Json -AsHashtable -DateKind String)
    }
}
$previous=Read-Verified 'docs/project/bkl046-matrice-chiusura-riscontri-v13-20261205/matrice.json' "$root\BKL046-matrice-chiusura-riscontri-v13-20261205\matrice.json"
$knowledge=Read-Verified 'docs/dsg-conoscenza-bkl046-bkl051-v41-20261205/conoscenza.json' "$root\DSG-conoscenza-BKL046-BKL051-v41-20261205\conoscenza.json"
$archive=Join-Path $root 'BKL046-NGC1850-ESO-grezzi-spettroscopici-20261205'
$giraffe=Read-Verified 'docs/evidenze/bkl046-ngc1850-giraffe-lr6-allocazioni-20261205/riscontro-a.json' "$archive\riscontro-a.json"
$uves=Read-Verified 'docs/evidenze/bkl046-ngc1850-uves580-compagne-giraffe-20261205/riscontro-uves-a.json' "$archive\riscontro-uves-a.json"
$emmi=Read-Verified 'docs/evidenze/bkl046-ngc1850-emmi-storico-20261205/EMMI-riscontro-a.json' "$archive\EMMI-riscontro-a.json"
$masks=Read-Verified 'docs/evidenze/bkl046-ngc1850-emmi-geometria-mos-20261205/EMMI-geometria-a.json' "$archive\EMMI-geometria-a.json"
$loss=Read-Verified 'docs/architecture/evidence/bkl051-f06-esclusioni-candidata-288-20261205/riscontro-a.json' "$work\BKL051-F06-esclusioni-candidata-288-20261205\riscontro-a.json"
$design=Read-Verified 'docs/architecture/evidence/bkl051-f06-ordine-minimax-esclusioni-20261205/distinta-a.json' "$work\BKL051-F06-ordine-minimax-esclusioni-20261205\distinta-a.json"
$fixture=Read-Verified 'docs/architecture/evidence/bkl051-f06-collaudo-minimax-integrato-20261205/riscontro-a.json' "$work\BKL051-F06-collaudo-minimax-integrato-20261205\riscontro-a.json"
$matrix=$previous.Body
if($previous.Record.sha256 -cne '034240f312d69f8e106feb9267721299ba9ca543e9d0bb984baf86b397513046' -or
   $knowledge.Record.sha256 -cne '0660d61ec6d6e0d87c87b446336620f43a39a723824b85da2bcd978eb08dca9d' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   @($matrix.openAxes | Where-Object open -ne $true).Count -or
   @($matrix.openOwnerCriteria | Where-Object status -ne 'NOT_YET_SATISFIED').Count -or
   @($matrix.families | Where-Object state -ne 'OPEN').Count -or $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){
    throw 'Matrice di partenza difforme.'
}
if($giraffe.Body.exposures.Count -ne 17 -or $giraffe.Body.nominalIntersections -ne 0 -or
   $uves.Body.pairedHeaderRecords -ne 21 -or $uves.Body.giraffeCompanionTablesRead -ne 4 -or
   $uves.Body.directUvesScienceFibreTablesRead -ne 0 -or $emmi.Body.observations.Count -ne 42 -or
   $masks.Body.masks['2'].listedSlitlets -ne 31 -or $masks.Body.masks['3'].listedSlitlets -ne 46 -or
   $masks.Body.source617CoverageVerified -ne $false -or
   $loss.Body.noiseMeasured -ne $false -or $design.Body.approvedAcquisitionPlan -ne $false -or
   $design.Body.reviewCsvSha256 -cne $fixture.Body.evidence.rosterSha256 -or
   $fixture.Body.evidence.checkedXisfStreams -ne 288 -or $fixture.Body.checkedPhysicalPauses -ne 48 -or
   $fixture.Body.checkedCalibrationOpticalDurations -ne 24 -or
   $fixture.Body.productionQualified -ne $false -or $fixture.Body.admissionRequested -ne $false){
    throw 'Esito delle evidenze difforme.'
}
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V14'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$matrix.latestKnowledgeReconciliation=$knowledge.Record
$entry=[ordered]@{axis='FILTER_COLOR/4'
    reviewedEvidence=@($giraffe.Record,$uves.Record,$emmi.Record,$masks.Record)
    measuredDomain='Grezzi FLAMES/GIRAFFE LR6, abbinamenti UVES e geometria storica NTT/EMMI per la sorgente 617 di NGC 1850.'
    supported='Nessuna copertura nominale della sorgente nelle 17 allocazioni LR6. Quattro tabelle GIRAFFE compagne delle 21 esposizioni UVES riproducono il censimento di tipo U del sottoinsieme. I 42 header EMMI documentano puntamenti, maschere e i centri in pixel di 31 e 46 slitlet.'
    remaining='Continuare il reperimento dello spettro indipendente. Verificare le tabelle UVES dirette e proiettare le maschere EMMI con pixel e registrazione assoluta prima di attribuire una copertura.'}
$matrix.evidenceByAxis=@($matrix.evidenceByAxis)+$entry
$filter=@($matrix.families|Where-Object family -eq 'FILTER_COLOR')
if($filter.Count -ne 1 -or @($matrix.openAxes|Where-Object id -eq $entry.axis).Count -ne 1){throw 'Asse non riconosciuto.'}
$filter[0].reviewedEvidence=@($filter[0].reviewedEvidence)+$entry.reviewedEvidence
$matrix.relatedBkl051ReviewEvidence=[ordered]@{evidence=@($loss.Record,$design.Record,$fixture.Record)
    reviewVariantSha256=$design.Body.reviewCsvSha256
    acquiredOnInstrument=$false
    admissionRequested=$false}
$stream=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$data=[Text.Encoding]::UTF8.GetBytes((($matrix|ConvertTo-Json -Depth 20)+[char]10));$stream.Write($data,0,$data.Length)}
finally{$stream.Dispose()}