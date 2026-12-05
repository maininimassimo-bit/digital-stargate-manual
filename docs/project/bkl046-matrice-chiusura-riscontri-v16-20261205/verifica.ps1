param([Parameter(Mandatory)][string]$Report)
$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$work='\\172.30.246.1\DSG-K-Work$'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='42b8b406fdb9112a758145d324dde31c801f5d83'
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
$previous=Read-Verified 'docs/project/bkl046-matrice-chiusura-riscontri-v15-20261205/matrice.json' "$root\BKL046-matrice-chiusura-riscontri-v15-20261205\matrice.json"
$knowledge=Read-Verified 'docs/dsg-conoscenza-bkl046-bkl051-v43-20261205/conoscenza.json' "$root\DSG-conoscenza-BKL046-BKL051-v43-20261205\conoscenza.json"
$windows=Read-Verified 'docs/evidenze/bkl046-a826-oh-bande-laterali-20261205/gruppi-24-omessi4-a.json' "$root\BKL046-30Dor-A826-OH-bande-laterali-20261205\gruppi-24-omessi4-a.json"
$omissions=Read-Verified 'docs/evidenze/bkl046-a826-oh-omissioni-estreme-20261205/omissioni-a.json' "$root\BKL046-30Dor-A826-OH-bande-laterali-20261205\omissioni-a.json"
$cubes=Read-Verified 'docs/evidenze/bkl046-a826-oh-cubi-campionamento-20261205/storico-a.json' "$root\BKL046-30Dor-A826-OH-cubi-campionamento-20261205\storico-a.json"
$remote=Read-Verified 'docs/evidenze/bkl046-a826-oh-consegna-24-ifu-20261205/riscontro-remoto.json' "$root\BKL046-30Dor-A826-OH-consegna-IFU-20261205\riscontro-remoto.json"
$legacy=Read-Verified 'docs/evidenze/bkl046-v571-verifica-vettori-remoti-20261205/riscontro-a.json' "$root\BKL046-v571-verifica-vettori-remoti-20261205\riscontro-a.json"
$related=Read-Verified 'docs/project/bkl051-f06-dossier-riscontri-336-20261205/riscontro-a.json' "$work\BKL051-F06-dossier-riscontri-336-20261205\riscontro-a.json"
$matrix=$previous.Body
if($previous.Record.sha256 -cne '94aeeeee5756d91f1d21f7876d3ba30fc39f1e5ed60e9557c73e8b45a2325984' -or
   $knowledge.Record.sha256 -cne '1e9d467231bdd46ea77ab46d5a42cddae5b420091a7e7258156060867dc8aa38' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   @($matrix.openAxes | Where-Object open -ne $true).Count -or
   @($matrix.openOwnerCriteria | Where-Object status -ne 'NOT_YET_SATISFIED').Count -or
   @($matrix.families | Where-Object state -ne 'OPEN').Count -or $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){
    throw 'Matrice di partenza difforme.'
}
if($windows.Body.ifus -ne 24 -or $windows.Body.slicesOnAllFiveSpectralChoices -ne 1036 -or
   $windows.Body.numberOfSubsets -ne 10626 -or $windows.Body.bySpectralChoice.widerCore.pose4MinusPose3.nonPositiveSubsets -ne 715 -or
   $omissions.Body.widerCore.nonPositiveExactlyAllQuartetsFromPool -ne $true -or
   $cubes.Body.distinctDetectorWindowKernels -ne 3 -or $cubes.Body.nativeCombinationsRead -ne 0 -or
   $remote.Body.verifiedExactMembers -ne 30 -or $remote.Body.publishedSummariesReproduced -ne 3 -or
   $remote.Body.physicalSkyModelVerified -ne $false -or
   $legacy.Body.directExactMembers -ne 9 -or $legacy.Body.directMissingMembers -ne 23 -or
   $legacy.Body.capsuleDeliveryVerified -ne $false -or
   $related.Body.operational.admissionRequested -ne $false -or $related.Body.pixInsightStarted -ne $false){
    throw 'Riscontro delle evidenze difforme.'
}
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V16'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$matrix.latestKnowledgeReconciliation=$knowledge.Record
$entry=[ordered]@{axis='DIFFUSE_BACKGROUND/3'
    reviewedEvidence=@($windows.Record,$omissions.Record,$cubes.Record,$remote.Record)
    measuredDomain='Quattro pose MUSE A826, 24 IFU, 1.036 slice comuni e cinque finestre OH. Proiezione sulla griglia storica ESO.'
    supported='Il contrasto posa meno cielo resta positivo in tutte le analisi. Con il nucleo ampio, 715 omissioni di quattro IFU rendono non positiva la mediana posa 4 meno posa 3. Sul cubo storico le cinque finestre corrispondono a tre combinazioni di canali. Le tre sintesi sui pixel del rivelatore sono ricostruibili byte per byte da GitHub.'
    remaining='Verificare la convergenza di muse_create_sky e il confronto sui cubi rigenerati. Non attribuire al cielo fisico le differenze dei pixel prima della sottrazione.'}
$matrix.evidenceByAxis=@($matrix.evidenceByAxis)+$entry
$family=@($matrix.families|Where-Object family -eq 'DIFFUSE_BACKGROUND')
if($family.Count -ne 1 -or @($matrix.openAxes|Where-Object id -eq $entry.axis).Count -ne 1){throw 'Asse non riconosciuto.'}
$family[0].reviewedEvidence=@($family[0].reviewedEvidence)+$entry.reviewedEvidence
$matrix.relatedBkl051ReviewEvidence=[ordered]@{evidence=@($related.Record)
    reviewVariantSha256=$related.Body.candidateRosterSha256
    acquiredOnInstrument=$false
    admissionRequested=$false}
$matrix.v571RemoteDeliveryEvidence=[ordered]@{evidence=$legacy.Record;exactMembers=9;missingDirectMembers=23;fullDeliveryVerified=$false}
$stream=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$data=[Text.Encoding]::UTF8.GetBytes((($matrix|ConvertTo-Json -Depth 20)+[char]10));$stream.Write($data,0,$data.Length)}
finally{$stream.Dispose()}
