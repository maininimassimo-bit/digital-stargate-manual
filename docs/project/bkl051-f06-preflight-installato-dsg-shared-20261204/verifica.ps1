param([Parameter(Mandatory=$true)][string]$Report)

$ErrorActionPreference='Stop'
$root='\\172.30.246.1\DSG-K-Work$\BKL051-F06-loader-sigillato-M51-20261204'
$stage='O:\BKL051-M51-F06-candidata-ingresso-operativo-20261204'
$runtime='C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt\dependencies'
$node=Join-Path $runtime 'node\bin\node.exe'
$python=Join-Path $runtime 'python\python.exe'
$pix='C:\Program Files\PixInsight\bin\PixInsight.exe'
$files=[ordered]@{
    Node=@($node,'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484')
    Python=@($python,'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d')
    PixInsight=@($pix,'76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943')
    OuterEntry=@((Join-Path $root 'avvia-ingresso.cjs'),'ce8c10e6191c46821a49df35071f31fada1fa6a35a82ae4d336a87c2b55d4518')
    InnerEntry=@((Join-Path $root 'ingresso.cjs'),'f74012e5c888a66621c20c1694340685c315eeaeb07341a67e4f100353a0f736')
}
$hashes=[ordered]@{}
foreach($key in $files.Keys){
    $actual=(Get-FileHash -LiteralPath $files[$key][0]).Hash.ToLowerInvariant()
    if($actual -cne $files[$key][1]){throw "Impronta difforme. $key"}
    $hashes[$key]=$actual
}
$state='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$active=Join-Path $state active.json
$before=[IO.File]::ReadAllBytes($active)
$initial=[Text.Encoding]::UTF8.GetString($before)|ConvertFrom-Json
$res='fe07f35f-ab77-430a-87b7-a529f2187768'
if($initial.reservation -cne $res){throw 'Prenotazione cambiata.'}
$archive=Join-Path $root F06-M51-ingresso-operativo-candidata.zip
$archiveSha='a3f6b0c813c96619eb12f9b1ac4ede6dcb7fada9d5e2f26f0b7e893bb09eb17a'
if((Get-FileHash -LiteralPath $archive).Hash -ine $archiveSha){throw 'Archivio F06 difforme.'}
Add-Type -AssemblyName System.IO.Compression.FileSystem
$package=[IO.Compression.ZipFile]::OpenRead($archive)
try {
    foreach($entry in $package.Entries){
        if($entry.FullName -notmatch '^[A-Za-z0-9_][A-Za-z0-9_./-]*$' -or
           @($entry.FullName.Split('/') | Where-Object {$_ -in '', '.', '..'}).Count -ne 0){
            throw 'Membro archivio non ordinario.'
        }
        $target=Join-Path $stage $entry.FullName
        $meta=Get-Item -LiteralPath $target -Force
        if($meta.PSIsContainer -or ($meta.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
           $meta.Length -ne $entry.Length){
            throw "Oggetto installato difforme. $($entry.FullName)"
        }
        $stream=$entry.Open()
        try {$pin=(Get-FileHash -InputStream $stream).Hash} finally {$stream.Dispose()}
        if((Get-FileHash -LiteralPath $target).Hash -cne $pin){throw "File installato difforme. $($entry.FullName)"}
    }
    $archiveMembers=$package.Entries.Count
} finally {$package.Dispose()}

$s=Get-Content -LiteralPath (Join-Path $stage 'package\sources.json') -Raw|ConvertFrom-Json
$m=Get-Content -LiteralPath (Join-Path $stage 'launcher\launcher-manifest.json') -Raw|ConvertFrom-Json -AsHashtable
if($s.modules.Count -ne 125 -or $m.Count -ne 24){throw 'Censimento moduli difforme.'}
$session=(Get-Process -Id $PID).SessionId
$readback=& $node (Join-Path $PSScriptRoot osserva-preflight.cjs) $stage $python $session 3
if($LASTEXITCODE -ne 0){throw 'Osservatore preflight interrotto.'}
$observed=$readback|ConvertFrom-Json
if($observed.attempts.Count -ne 3){throw 'Tentativi incompleti.'}
$states=@(foreach($a in $observed.attempts){
    [ordered]@{verdict=$a.verdict;sameParent=$a.facts.parentMatched;
               session=$a.facts.session;session0Visible=($null -ne $a.facts -and $a.facts.session0 -gt 0);
               pixInsightInstances=$a.facts.pixInsight}
})
$baseline='dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9'
foreach($n in 'active.json',"$res-acquired.json"){
    if((Get-FileHash -LiteralPath (Join-Path $state $n)).Hash -ine $baseline){throw "Registro difforme $n"}
}
if((Get-FileHash -LiteralPath (Join-Path $state "$res-original.json")).Hash -ine
    '628532c6a7483fdfb55b38693c9e7f45abee9bf153ff23a75f9068f45f143ad4' -or
    (Test-Path -LiteralPath (Join-Path $state "$res-released.json"))){throw 'Originale o rilascio difforme.'}
$p=Get-Process PixInsight -ErrorAction Stop
$result=[ordered]@{
    schema='BKL051_F06_INSTALLED_RUNTIME_INVENTORY_V1'
    archiveSha256=$archiveSha
    archivedMembersMatchingStage=$archiveMembers
    launcherModules=$m.Count
    pythonModules=$s.modules.Count
    runtimeAndWrapperSha256=$hashes
    pixInsightFileVersion=(Get-Item -LiteralPath $pix).VersionInfo.FileVersion
    coordinatorPinnedFiles=$observed.coordinatorPinnedFiles
    processInventoryChecks=$states
    existingPixInsightSession=$p.SessionId
    existingPixInsightStillPresent=$true
    heldReservation=$true
    prerequisitesVerified=@('runtime pins','installed stage bytes','installed coordinator','process inventory visibility')
    prerequisitesOutstanding=@('production trust','controlled camera and monitor acquisitions','empty PixInsight inventory','R4 admission')
    productionPreflightPassed=$false
    admissionRequested=$false
    pixInsightStarted=$false
}
$bytes=[Text.Encoding]::UTF8.GetBytes(($result|ConvertTo-Json -Depth 10)+[Environment]::NewLine)
$f=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$f.Write($bytes,0,$bytes.Length)}finally{$f.Dispose()}
$result|ConvertTo-Json -Depth 10 -Compress
