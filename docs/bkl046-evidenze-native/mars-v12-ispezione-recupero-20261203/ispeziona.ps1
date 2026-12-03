[CmdletBinding()]
param([string]$Report)

$ErrorActionPreference='Stop'
$root='K:\DigitalStarGate\pixinsight-coordination-20261114-r1'
$state=Join-Path $root 'state'
$res='fe07f35f-ab77-430a-87b7-a529f2187768'
$operation='BKL046_MARS_UI_QUALIFICATION_DSG_SHARED_1719_001'
$originalPid=12004
$windowFileTime='134407791390663560'

function Get-Pin([string]$File){
    (Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash.ToLowerInvariant()
}

function Assert-Equal($Actual,$Expected,[string]$Reason){
    if($Actual -cne $Expected){throw $Reason}
}

Assert-Equal $env:COMPUTERNAME.ToUpperInvariant() 'DSG-SHARED' 'WRONG_HOST'
Assert-Equal (Get-Pin (Join-Path $root 'CURRENT.json')) 'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd' 'CURRENT_CHANGED'
Assert-Equal (Get-Pin (Join-Path $root 'coordinator.py')) 'd09aab4e9e1d20841503dbd6f4a520b7a2d4b738eeb06adecd339f7cf59b2335' 'GUARDIAN_CHANGED'
$expected=[ordered]@{
    'active.json'='dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9'
    "$res-acquired.json"='dd924326222921e870ff0d2dfeb41d82f353358127f3f5000ea76c7ed24107a9'
    "$res-original.json"='628532c6a7483fdfb55b38693c9e7f45abee9bf153ff23a75f9068f45f143ad4'
}
$lock=[IO.File]::Open((Join-Path $state 'host.lock'),'Open','ReadWrite','None')
try{
    foreach($name in $expected.Keys){Assert-Equal (Get-Pin (Join-Path $state $name)) $expected[$name] 'R4_ORIGINAL_CHANGED'}
    $active=Get-Content -Raw -LiteralPath (Join-Path $state 'active.json') | ConvertFrom-Json
    $parent=Get-Content -Raw -LiteralPath (Join-Path $state "$res-original.json") | ConvertFrom-Json
    Assert-Equal $active.reservation $res 'WRONG_RESERVATION'
    Assert-Equal $active.operation $operation 'WRONG_OPERATION'
    Assert-Equal $active.milestone 'BKL-046' 'WRONG_MILESTONE'
    foreach($suffix in 'released','administrative-disposition','interrupted-active'){
        if(Test-Path -LiteralPath (Join-Path $state "$res-$suffix.json")){throw 'END_RECORD_ALREADY_EXISTS'}
    }
    foreach($ancestor in $active.coordinatorPid,$parent.pid,$parent.callerPid){
        if(Get-Process -Id $ancestor -ErrorAction SilentlyContinue){throw 'ANCESTOR_PID_PRESENT'}
    }
    $apps=@(Get-Process -Name PixInsight -ErrorAction SilentlyContinue)
    if($apps.Count -ne 1 -or $apps[0].Id -ne $originalPid){throw 'PIXINSIGHT_INVENTORY_CHANGED'}
    $app=$apps[0]
    Assert-Equal $app.StartTime.ToUniversalTime().ToFileTimeUtc().ToString() $windowFileTime 'PIXINSIGHT_BIRTH_CHANGED'
    Assert-Equal $app.MainWindowHandle.ToInt64() 66816 'PIXINSIGHT_WINDOW_CHANGED'
    Assert-Equal $app.SessionId 2 'PIXINSIGHT_SESSION_CHANGED'
    Assert-Equal (Get-Pin $app.Path) '76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943' 'PIXINSIGHT_BINARY_CHANGED'
    $launch=Get-CimInstance Win32_Process -Filter "ProcessId=$originalPid"
    Assert-Equal $launch.ParentProcessId $parent.pid 'PIXINSIGHT_PARENT_CHANGED'
    $scriptPath="O:\BKL046-MARS-UI-qualification\runs\$res\qualifica.js"
    $plannedArgument='-r='+$scriptPath
    if(!$launch.CommandLine.EndsWith($plannedArgument,[StringComparison]::Ordinal)){throw 'PIXINSIGHT_COMMAND_CHANGED'}
    Assert-Equal (Get-Pin $scriptPath) 'fc6c227a307302ae35d353245140d9ea43f19682362cd074081658e2831414b6' 'PIXINSIGHT_SCRIPT_CHANGED'
    foreach($name in $expected.Keys){Assert-Equal (Get-Pin (Join-Path $state $name)) $expected[$name] 'R4_ORIGINAL_DRIFT'}
    $app.Refresh()
    Assert-Equal $app.StartTime.ToUniversalTime().ToFileTimeUtc().ToString() $windowFileTime 'PIXINSIGHT_BIRTH_DRIFT'
    $result=[ordered]@{
       schema='BKL046_MARS_V12_RETAINED_RECOVERY_INSPECTION_V1'
       host=$env:COMPUTERNAME
       observedUtc=[DateTime]::UtcNow.ToString('o')
       reservation=$res
       operation=$operation
       recordHashes=$expected
       hostLockExclusivelyOpened=$true
       pixInsightPid=$originalPid
       pixInsightCreationFiletime=$windowFileTime
       pixInsightSession=$app.SessionId
       pixInsightWindow=$app.MainWindowHandle.ToInt64()
       originalParentPid=$parent.pid
       ancestorPidsAbsent=@($active.coordinatorPid,$parent.pid,$parent.callerPid)
       completedReleasePresent=$false
       recoveryAuthorizedByInspection=$false
       windowInputSent=$false
       registryWritten=$false
    }
}finally{$lock.Dispose()}
$json=$result | ConvertTo-Json -Depth 8
if($Report){
    $stream=[IO.File]::Open($Report,'CreateNew','Write','None')
    try{
       $bytes=[Text.Encoding]::UTF8.GetBytes($json+[Environment]::NewLine)
       $stream.Write($bytes,0,$bytes.Length)
       $stream.Flush($true)
    }finally{$stream.Dispose()}
}
$json
