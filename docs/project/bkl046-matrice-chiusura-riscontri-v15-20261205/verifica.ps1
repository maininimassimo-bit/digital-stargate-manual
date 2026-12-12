param([Parameter(Mandatory)][string]$Report)
$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$work='\\172.30.246.1\DSG-K-Work$'
$repo='maininimassimo-bit/digital-stargate-manual'
$tip='34246727fb408825c03320f68d34a5e0f6998fcf'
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
$previous=Read-Verified 'docs/project/bkl046-matrice-chiusura-riscontri-v14-20261205/matrice.json' "$root\BKL046-matrice-chiusura-riscontri-v14-20261205\matrice.json"
$knowledge=Read-Verified 'docs/dsg-conoscenza-bkl046-bkl051-v42-20261205/conoscenza.json' "$root\DSG-conoscenza-BKL046-BKL051-v42-20261205\conoscenza.json"
$dq=Read-Verified 'docs/evidenze/bkl046-f656n-ngc6888-censimento-dq-20261205/riscontro-a.json' "$root\BKL046-F656N-NGC6888-censimento-DQ-20261205\riscontro-a.json"
$stage=Read-Verified 'docs/evidenze/bkl046-f656n-ngc6888-stadi-dq-20261205/riscontro-a.json' "$root\BKL046-F656N-NGC6888-stadi-DQ-20261205\riscontro-a.json"
$assoc=Read-Verified 'docs/evidenze/bkl046-f656n-ngc6888-associazioni-drizzlepac-20261205/associazioni-a.json' "$root\BKL046-F656N-NGC6888-stadi-DQ-20261205\associazioni-a.json"
$inputs=Read-Verified 'docs/evidenze/bkl046-f656n-ngc6888-ingressi-replay-20261205/ingressi-replay-a.json' "$root\BKL046-F656N-NGC6888-replay-DrizzlePac-20261205\ingressi-replay-a.json"
$seed=Read-Verified 'docs/evidenze/bkl046-f656n-ngc6888-iso-coda-20261205/seed-riscontro.json' "$root\BKL046-F656N-NGC6888-replay-DrizzlePac-20261205\seed-riscontro.json"
$design=Read-Verified 'docs/evidenze/bkl051-f06-estensione-controbilanciata-336-20261205/riscontro-a.json' "$work\BKL051-F06-estensione-controbilanciata-336-20261205\riscontro-a.json"
$roster=Read-Verified 'docs/evidenze/bkl051-f06-roster-336-revisione-20261205/distinta-a.json' "$work\BKL051-F06-estensione-controbilanciata-336-20261205\distinta-a.json"
$fixture=Read-Verified 'docs/evidenze/bkl051-f06-collaudo-integrato-336-20261205/riscontro-a.json' "$work\BKL051-F06-collaudo-integrato-336-20261205\riscontro-a.json"

$matrix=$previous.Body
if($previous.Record.sha256 -cne 'afa3ac6583e6a433231fdce817e5221913eef363434d93cdeb68c878e33ce27d' -or
   $knowledge.Record.sha256 -cne 'ed4f784d3aacdb927524c7039fbeac4a845a4c80e3dc6d028c86745b55e5656d' -or
   $matrix.families.Count -ne 7 -or $matrix.openAxes.Count -ne 25 -or $matrix.openOwnerCriteria.Count -ne 19 -or
   @($matrix.openAxes | Where-Object open -ne $true).Count -or
   @($matrix.openOwnerCriteria | Where-Object status -ne 'NOT_YET_SATISFIED').Count -or
   @($matrix.families | Where-Object state -ne 'OPEN').Count -or $matrix.scientificClosures -ne 0 -or $matrix.criteriaPromoted -ne 0){
    throw 'Matrice di partenza difforme.'
}
$first=$stage.Body.exposures['ifiv01leq'].byChip
$flagged=([int]$first['1'].bitBoth+$first['1'].bitFlcOnly+$first['2'].bitBoth+$first['2'].bitFlcOnly)
$dqMax=0
foreach($pair in $dq.Body.pairs){
    $min=($pair.pooledStrict['3.0']|Measure-Object -Minimum).Minimum
    $dqMax=[Math]::Max($dqMax,$min)
}
if($dq.Body.pairs.Count -ne 6 -or $dq.Body.numberOfFLCs -ne 5 -or $dqMax -ne 2 -or
   $dq.Body.scientificClosures -ne 0 -or $flagged -ne 5647085 -or
   $assoc.Body.visits.Count -ne 2 -or $inputs.Body.mdriztab.row -ne 42 -or $inputs.Body.replayExecuted -ne $false -or
   $seed.Body.calibratedInputCount -ne 10 -or $seed.Body.memberCount -ne 144 -or
   $seed.Body.readbackAll -ne $true -or $seed.Body.executed -ne $false -or
   $design.Body.posesAdded -ne 48 -or $design.Body.onlyAnalyticalDesign -ne $true -or
   $roster.Body.reviewOnly -ne $true -or $roster.Body.candidateSha256 -cne $fixture.Body.evidence.rosterSha256 -or
   $fixture.Body.evidence.checkedXisfStreams -ne 336 -or $fixture.Body.checkedPhysicalPauses -ne 56 -or
   $fixture.Body.checkedCalibrationOpticalDurations -ne 24 -or
   $fixture.Body.productionQualified -ne $false -or $fixture.Body.admissionRequested -ne $false){
    throw 'Evidenze nuove difformi.'
}
$matrix.schema='BKL046_CLOSURE_MATRIX_IMPLEMENTATION_AUDIT_20261205_V15'
$matrix.previousClosureMatrix=$previous.Record
$matrix.githubReadBackTip=$tip
$matrix.latestKnowledgeReconciliation=$knowledge.Record
$entry=[ordered]@{axis='FILTER_COLOR/3'
    reviewedEvidence=@($dq.Record,$stage.Record,$assoc.Record,$inputs.Record,$seed.Record)
    measuredDomain='Cinque pose WFC3 F656N NGC 6888, sei coppie con copertura geometrica, due associazioni AstroDrizzle e dieci immagini FLT/FLC congelate.'
    supported='A 3 pixel il più piccolo dei tre gruppi di supporto ha al massimo 2 sorgenti per coppia. Le maschere FLT e FLC differiscono. La posa ifiv01leq ha 5.647.085 pixel FLC con bit 4096. Le impostazioni della pipeline e gli ingressi del replay sono documentati.'
    remaining='Completare il replay sulle copie dei FITS, riconciliare il bit 4096 rispetto ai prodotti di archivio e verificare separatamente supporto, calibrazione e ruoli indipendenti prima di usare la coorte fotometrica.'}
$matrix.evidenceByAxis=@($matrix.evidenceByAxis)+$entry
$filter=@($matrix.families|Where-Object family -eq 'FILTER_COLOR')
if($filter.Count -ne 1 -or @($matrix.openAxes|Where-Object id -eq $entry.axis).Count -ne 1){throw 'Asse non riconosciuto.'}
$filter[0].reviewedEvidence=@($filter[0].reviewedEvidence)+$entry.reviewedEvidence
$matrix.relatedBkl051ReviewEvidence=[ordered]@{evidence=@($design.Record,$roster.Record,$fixture.Record)
    reviewVariantSha256=$roster.Body.candidateSha256
    acquiredOnInstrument=$false
    admissionRequested=$false}
$stream=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$data=[Text.Encoding]::UTF8.GetBytes((($matrix|ConvertTo-Json -Depth 20)+[char]10));$stream.Write($data,0,$data.Length)}
finally{$stream.Dispose()}
