$ErrorActionPreference='Stop'
$root='U:\coordinatore-r4-bkl046'
$base=Join-Path $root 'BKL046-BN-custodia-nativa-v637'
$run=Join-Path $root 'BKL046-BN-osservatore-integrato-v635\lab-d3a78442948f4f13a2161dc800ad89cc'
$s=Get-ChildItem "$run\staging" -Directory | Select-Object -First 1
$dossier=Join-Path "$run\dossier" $s.Name
$ready=Get-Content "$($s.FullName)\window-ready.json" -Raw | ConvertFrom-Json -AsHashtable
$report=Get-Content "$root\BKL046-BN-osservatore-integrato-v635\riscontro-r4.json" -Raw | ConvertFrom-Json -AsHashtable
$msg=@{scope=$ready.scope;staged=$ready.staged;witness=$report.cases[0].witness;observedExclusiveGuard=$true;nativeCommandVerified=$true}
$pkg=Get-AppxPackage -Name 'OpenAI.CodexPrimaryRuntime*'|Sort-Object Version -Descending|Select-Object -First 1
$py=Join-Path $pkg.InstallLocation 'dependencies\python\python.exe'
$statefile='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state\active.json'
$before=(Get-FileHash -LiteralPath $statefile).Hash
$reservation=$ready.scope.reservation
$results=foreach($mode in 'success','unlocked','changed-original','changed-child'){
    $lab=New-Item -ItemType Directory -Path (Join-Path "$base\lab" ($mode+'-'+[guid]::NewGuid().ToString('N').Substring(0,8)))
    $state=New-Item -ItemType Directory -Path "$($lab.FullName)\state"
    $staging=New-Item -ItemType Directory -Path "$($lab.FullName)\staging"
    $case=New-Item -ItemType Directory -Path (Join-Path $staging.FullName $s.Name)
    foreach($name in 'pjsr-fixture','window-observed','capture-entry.js','admission-binding.json','matrix.json','window-ready.json','window-exit.json'){
        Copy-Item -LiteralPath (Join-Path $s.FullName $name) -Destination $case.FullName -Recurse
    }
    Copy-Item -LiteralPath "$dossier\acquired.json" -Destination "$($state.FullName)\active.json"
    Copy-Item -LiteralPath "$dossier\acquired.json" -Destination "$($state.FullName)\$reservation-acquired.json"
    Copy-Item -LiteralPath "$dossier\original.json" -Destination "$($state.FullName)\$reservation-original.json"
    [IO.File]::WriteAllBytes("$($state.FullName)\host.lock", [byte[]]@())
    if($mode -eq 'changed-original'){Add-Content -LiteralPath "$($state.FullName)\$reservation-original.json" -Value ' '}
    $inputMsg=$msg|ConvertTo-Json -Depth 10 -Compress
    if($mode -eq 'changed-child'){
        $inputMsg=$inputMsg.Replace($msg.witness.imageSha256,('f'*64))
    }
    $held=$null
    if($mode -ne 'unlocked'){
        $held=[IO.File]::Open("$($state.FullName)\host.lock",'Open','ReadWrite','None')
    }
    try{
        $lines=$inputMsg | & $py -I -S -B "$base\custodia.py" fixture $root $lab.FullName 2>&1
        $code=$LASTEXITCODE
    } finally {if($held){$held.Dispose()}}
    if($mode -eq 'success'){
        if($code){throw ($lines -join [char]10)}
        $sealed=($lines -join [char]10)|ConvertFrom-Json
        $pin=(Get-FileHash -LiteralPath "$($case.FullName)\custody-before-release.json").Hash
        if($pin -ine $sealed.archiveSha256 -or $sealed.verifiedXisfCount -ne 24 -or $sealed.kind -ne 'fixture' -or $sealed.nativeAdmissionVerified){throw 'Riscontro incoerente'}
        [ordered]@{mode=$mode;receipt=$true;verifiedXisfCount=24;sha256=$sealed.archiveSha256;r4Records=$sealed.r4PreReleaseSha256}
    }else{
        $expected=@{unlocked='R4_GUARDIAN_LOCK_NOT_HELD';'changed-original'='R4_ACTIVE_OR_ORIGINAL_CHANGED';'changed-child'='BN_ORIGINAL_CHILD_EXIT_MISMATCH'}[$mode]
        if($code -eq 0 -or ($lines -join [char]10) -notmatch [regex]::Escape($expected) -or (Test-Path -LiteralPath "$($case.FullName)\custody-before-release.json")){
            throw "$mode esito imprevisto $($lines -join [char]10)"
        }
        [ordered]@{mode=$mode;receipt=$false;error=$expected}
    }
}
$after=(Get-FileHash -LiteralPath $statefile).Hash
if($before -ne $after){throw 'Registro canonico cambiato'}
[ordered]@{schema='BKL046-BN-bound-native-custody-fixture-v637';cases=@($results);canonicalActiveSha256BeforeAfter=$after.ToLowerInvariant();admissionRequested=$false;pixInsightStarted=$false} |
    ConvertTo-Json -Depth 10 | Set-Content -LiteralPath "$base\riscontro.json" -Encoding utf8
$results | ConvertTo-Json -Depth 5
