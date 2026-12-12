$ErrorActionPreference='Stop'
if($env:COMPUTERNAME -ine 'DSG-SHARED'){throw 'Host inatteso'}
$h='U:\coordinatore-r4-bkl046'
$k='K:\DigitalStarGate\pixinsight-coordination-20261114-r1'
$ledger=Join-Path $k 'state'
function Check-Pin($file,$pin){
    $item=Get-Item -LiteralPath $file
    if($item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
       (Get-FileHash -LiteralPath $file).Hash -ine $pin){throw "Impronta inattesa $($item.Name)"}
}
function Read-State($path){
    try{
        $data=[IO.File]::ReadAllBytes($path)
        [pscustomobject]@{
            present=$true
            bytes=$data.Length
            hash=[Convert]::ToHexString([Security.Cryptography.SHA256]::HashData($data)).ToLowerInvariant()
            content=([Text.Encoding]::UTF8.GetString($data)|ConvertFrom-Json)
        }
    }catch{
        $failure=$_.Exception.GetBaseException()
        if($failure -isnot [IO.FileNotFoundException]){throw}
        [pscustomobject]@{present=$false}
    }
}
foreach($entry in @(
    @((Join-Path $k 'CURRENT.json'),'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd'),
    @((Join-Path $k 'MANIFEST-R4.json'),'61d38f0160ba2650cea167e7e1a5fbe5af1d4b448ddc085f2f8845f36e7a4150'),
    @((Join-Path $k 'coordinator.py'),'d09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335'),
    @('C:\Program Files\PixInsight\bin\PixInsight.exe','76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943'),
    @((Join-Path $h 'BKL046-MARS-ZTF-chiamante-PJSR-20261204\chiamante.js'),'1f99e4b8bab2885e76d68a52baf38bbc9aceb47f2d64bb9f94fd284716f77a30'),
    @((Join-Path $h 'BKL046-MARS-ZTF-bundle-PJSR-20261204\bundle-pjsr.js'),'0cce69bd54cca1c27548999f1e7faa5df144c24246f6cfcf9687f519ddded9ad')
)){
    Check-Pin $entry[0] $entry[1]
}
$registry=Read-State (Join-Path $ledger 'active.json')
if($registry.present){
    $id=[string]$registry.content.reservation
    if($id -cnotmatch '^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$'){throw 'Prenotazione anomala'}
    $acquired=Read-State (Join-Path $ledger "$id-acquired.json")
    $original=Read-State (Join-Path $ledger "$id-original.json")
    $released=Read-State (Join-Path $ledger "$id-released.json")
}
$processes=@(Get-Process -Name PixInsight -ErrorAction SilentlyContinue)
$boundParent=$null
if($registry.present -and $original.present){
    $boundParent=Get-Process -Id $original.content.pid -ErrorAction SilentlyContinue
}
$boundParentMatches=$null -ne $boundParent -and $boundParent.StartTime.ToFileTimeUtc() -eq [long]$original.content.creationFiletime
$recovery=Join-Path $h 'BKL046-MARS-v12-oggetto-recupero-20261203\oggetto.json'
Check-Pin $recovery '3032fe8ef24187e615529fa93a34b18a51eea333d3497b0a3c313b2eb169497c'
$targetRecovery=Get-Content -LiteralPath $recovery -Raw|ConvertFrom-Json
$instance=$processes|Where-Object Id -eq $targetRecovery.window.pid
$pixInsightIdentityMatch=($null -ne $instance -and $registry.present -and
    $registry.content.reservation -ceq $targetRecovery.reservation -and
    $instance.StartTime.ToFileTimeUtc() -eq [long]$targetRecovery.window.creationFiletime -and
    $instance.SessionId -eq $targetRecovery.window.session)
$windowMatch=$pixInsightIdentityMatch -and $instance.MainWindowHandle.ToInt64() -eq [long]$targetRecovery.window.hwnd
$guardianPresent=$false
if($registry.present){
    $guardianPresent=$null -ne (Get-Process -Id $registry.content.coordinatorPid -ErrorAction SilentlyContinue)
}
$install='C:\Program Files\DSG-MARS-UI-v13'
$control='C:\Program Files\DSG-MARS-UI-control-v13'
$custody='O:\BKL046-MARS-custodia-v13'
$distinctEnrollments=0
if(Test-Path -LiteralPath $custody -PathType Container){
    $distinctEnrollments=@(Get-ChildItem -LiteralPath $custody -Directory|Where-Object {
        $_.Name -cmatch '^iscrizione-v13-[a-f0-9]{32}$'
    }).Count
}
$exe='C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe'
$metrics=& $exe -I -S -B (Join-Path $PSScriptRoot 'risorse.py') 'C:\' 'O:\' 'U:\'
if($LASTEXITCODE -ne 0){throw 'Risorse di sistema non verificabili'}
$metrics=$metrics|ConvertFrom-Json
$after=Read-State (Join-Path $ledger 'active.json')
if($after.present -ne $registry.present -or ($registry.present -and $after.hash -cne $registry.hash)){
    throw 'Registro mutato durante il riscontro'
}
$notes=[ordered]@{
    schema='DSG_MARS_PRODUCTION_READ_ONLY_PREFLIGHT_V1'
    observedUtc=[DateTime]::UtcNow.ToString('o')
    host=$env:COMPUTERNAME
    runtimePolicyAndCandidatePinsMatched=7
    r4=[ordered]@{
        activeRecord=$registry.present
        milestone=$registry.content.milestone
        acquiredMatches=($null -ne $acquired -and $acquired.present -and $acquired.hash -ceq $registry.hash)
        originalPresent=($null -ne $original -and $original.present)
        releaseReceiptPresent=($null -ne $released -and $released.present)
        recordedGuardianPidPresent=$guardianPresent
        boundParentProcessPresent=($null -ne $boundParent)
        boundParentIdentityMatches=$boundParentMatches
        pixInsightRecoveryIdentityMatches=$pixInsightIdentityMatch
        pixInsightRecoveryWindowMatches=$windowMatch
        pixInsightProcessCount=$processes.Count
    }
    v13=[ordered]@{
        programmeInstalled=(Test-Path -LiteralPath $install -PathType Container)
        signedControlInstalled=(Test-Path -LiteralPath $control -PathType Container)
        custodyRootPresent=(Test-Path -LiteralPath $custody -PathType Container)
        enrollmentDirectories=$distinctEnrollments
    }
    resources=$metrics
    scopes=[ordered]@{
        marsScienceDriverAndBundleBytesVerified=$true
        signedProductionScientificLauncherReadBack=$false
        canonicalAdmissionRequested=$false
        registryWritePerformed=$false
    }
}
$notes|ConvertTo-Json -Depth 9