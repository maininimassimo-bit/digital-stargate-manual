[CmdletBinding()]
param(
    [ValidateSet('Inspect','Before','After','Fixture')][string]$Mode='Inspect',
    [string]$EarliestUtc
)
$ErrorActionPreference='Stop'
$source='O:\BKL046-MARS-PJSR-commissioning-v375'
$target='C:\Program Files\DSG-MARS-PJSR-1719-Control'
$service='DSGMarsPjsrIssuer'
$sid='S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139'
$state='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$reservation='4cbfc473-7bd6-4314-a58c-92728127a9e8'
$activePin='8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a'
$originalPin='a716bdb51c7778d0f0da27c00de5b9d12f0892ebe58e96cb3e8bb4410b02eaf7'
$manifestPin='d5081a2b1cc466dac0b5333b7f9923d945f3e42947f97964ef30164e2ace9146'

function Assert-Keys($Row,[string[]]$Names) {
    if($null -eq $Row -or (@($Row.PSObject.Properties.Name|Sort-Object)-join ',') -cne
       (@($Names|Sort-Object)-join ',')){throw 'PJSR_VERIFY_RECORD_FIELDS'}
}
function Require-Leaf([string]$Path) {
    $file=Get-Item -LiteralPath $Path -Force
    if($file.PSIsContainer -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint)){
        throw 'PJSR_VERIFY_FILE_TYPE'
    }
    return $file
}
function Require-Directory([string]$Path) {
    $current=Get-Item -LiteralPath $Path -Force
    if(!$current.PSIsContainer -or ($current.Attributes -band [IO.FileAttributes]::ReparsePoint)){
        throw 'PJSR_VERIFY_DIRECTORY_TYPE'
    }
}
function Require-Acl([string]$Path,[bool]$Directory,[bool]$Output) {
    $acl=Get-Acl -LiteralPath $Path
    $raw=[Security.AccessControl.RawSecurityDescriptor]::new($acl.GetSecurityDescriptorBinaryForm(),0)
    if($raw.Owner.Value -ne 'S-1-5-32-544' -or !$acl.AreAccessRulesProtected -or !$raw.DiscretionaryAcl){
        throw 'PJSR_VERIFY_ACL_OWNER_OR_PROTECTION'
    }
    $flags=if($Directory){3}else{0}
    $rights=if($Output){0x1301bf}else{0x1200a9}
    $wanted=@("S-1-5-32-544|0|$flags|2032127","S-1-5-18|0|$flags|2032127",
        "S-1-5-32-545|0|$flags|1179817","$sid|0|$flags|$rights")
    $seen=@(foreach($ace in $raw.DiscretionaryAcl){
        '{0}|{1}|{2}|{3}' -f $ace.SecurityIdentifier.Value,([int]$ace.AceType),([int]$ace.AceFlags),$ace.AccessMask
    })
    if((($seen|Sort-Object)-join ';') -cne (($wanted|Sort-Object)-join ';')){
        throw 'PJSR_VERIFY_ACL_SCOPE'
    }
}
function Confirm-Canonical {
    if(Get-Process -Name PixInsight -ErrorAction SilentlyContinue){throw 'PJSR_VERIFY_PIXINSIGHT_PRESENT'}
    foreach($pair in @(@('active.json',$activePin),@("$reservation-acquired.json",$activePin),
                      @("$reservation-original.json",$originalPin))){
        $file=Require-Leaf (Join-Path $state $pair[0])
        if((Get-FileHash -LiteralPath $file.FullName).Hash -ine $pair[1]){throw 'PJSR_VERIFY_R4_PIN'}
    }
    if(Test-Path -LiteralPath (Join-Path $state "$reservation-released.json")){throw 'PJSR_VERIFY_R4_RELEASE'}
}
function Confirm-Report($Row) {
    Assert-Keys $Row @('schema','runtime','r4ReadOnly','r4WriteProbes','allR4WritesDenied','serviceSession','canonicallyAdmitted','pixInsightStarted')
    Assert-Keys $Row.runtime @('version','dpapi')
    Assert-Keys $Row.r4ReadOnly @('readable','activePresent','activeSha256')
    foreach($value in @($Row.runtime.dpapi,$Row.r4ReadOnly.readable,$Row.r4ReadOnly.activePresent,
        $Row.canonicallyAdmitted,$Row.pixInsightStarted,$Row.allR4WritesDenied)){
        if($value -isnot [bool]){throw 'PJSR_VERIFY_RESULT_TYPE'}
    }
    if($Row.serviceSession -isnot [int] -and $Row.serviceSession -isnot [long]){throw 'PJSR_VERIFY_RESULT_TYPE'}
    if($Row.schema -cne 'BKL046_MARS_PJSR_SERVICE_COMMISSIONING_V1' -or
       $Row.runtime.version -cne '24.22.3' -or $Row.runtime.dpapi -cne $true -or
       $Row.r4ReadOnly.readable -cne $true -or $Row.r4ReadOnly.activePresent -cne $true -or
       $Row.r4ReadOnly.activeSha256 -cne $activePin -or $Row.serviceSession -cne 0 -or
       $Row.canonicallyAdmitted -cne $false -or $Row.pixInsightStarted -cne $false -or
       $Row.allR4WritesDenied -cne $true){throw 'PJSR_VERIFY_RESULT_SCOPE'}
    $dirKeys=@('addFile','addDirectory','deleteChild','writeEa','writeAttributes','delete','writeDac','writeOwner')
    $fileKeys=@('addFile','writeEa','writeAttributes','delete','writeDac','writeOwner','append')
    $groups=@('state','coordinatorRoot','projectRoot','volumeRoot','host.lock','active.json')
    Assert-Keys $Row.r4WriteProbes $groups
    foreach($key in $groups){
        $matrix=$Row.r4WriteProbes.$key
        if($key -match '\.'){Assert-Keys $matrix $fileKeys}else{Assert-Keys $matrix $dirKeys}
        foreach($right in $matrix.PSObject.Properties){
            if($right.Value -isnot [ValueType] -or $right.Value -is [bool] -or $right.Value -ne 5){
                throw 'PJSR_VERIFY_WRITE_ACCESS'
            }
        }
    }
}

if([Environment]::MachineName -ine 'DSG-SHARED'){throw 'PJSR_VERIFY_HOST'}
Confirm-Canonical
$manifest=Require-Leaf (Join-Path $source 'commissioning-manifest.json')
if((Get-FileHash -LiteralPath $manifest.FullName).Hash -ine $manifestPin){throw 'PJSR_VERIFY_MANIFEST_PIN'}
$spec=Get-Content -LiteralPath $manifest.FullName -Raw | ConvertFrom-Json
$resultFile=Join-Path $target 'probe-output\probe-result.json'
$installed=Get-Service -Name $service -ErrorAction SilentlyContinue
if($Mode -eq 'Inspect'){
    [ordered]@{computer=[Environment]::MachineName;servicePresent=$null -ne $installed;
        targetPresent=Test-Path -LiteralPath $target;manifestFiles=$spec.files.Count;
        resultPresent=Test-Path -LiteralPath $resultFile;activeSha256=$activePin;started=$false}|ConvertTo-Json -Compress
    return
}
if($Mode -eq 'Fixture'){
    $dirs=@('state','coordinatorRoot','projectRoot','volumeRoot')
    $files=@('host.lock','active.json')
    $map=[ordered]@{}
    foreach($name in ($dirs+$files)){
        $row=[ordered]@{addFile=5;writeEa=5;writeAttributes=5;delete=5;writeDac=5;writeOwner=5}
        if($name -in $dirs){$row.addDirectory=5;$row.deleteChild=5}else{$row.append=5}
        $map[$name]=$row
    }
    $result=[ordered]@{schema='BKL046_MARS_PJSR_SERVICE_COMMISSIONING_V1';runtime=@{version='24.22.3';dpapi=$true};
        r4ReadOnly=@{readable=$true;activePresent=$true;activeSha256=$activePin};
        r4WriteProbes=$map;allR4WritesDenied=$true;serviceSession=0;canonicallyAdmitted=$false;pixInsightStarted=$false}
    $raw=$result|ConvertTo-Json -Depth 6
    Confirm-Report ($raw|ConvertFrom-Json)
    foreach($case in @('access','missing','active')){
        $row=$raw|ConvertFrom-Json
        switch($case){
            'access' {$row.r4WriteProbes.state.writeDac=0}
            'missing' {$row.r4WriteProbes.PSObject.Properties.Remove('active.json')}
            'active' {$row.r4ReadOnly.activeSha256='0'*64}
        }
        try{Confirm-Report $row;throw 'FIXTURE_ACCEPTED'}catch{
            if($_.Exception.Message -cnotmatch '^PJSR_VERIFY_'){throw}
        }
    }
    Confirm-Canonical
    [ordered]@{fixtureAccepted=$true;rejected=@('writeAllowed','matrixIncomplete','activeHashDrift');serviceStarted=$false}|ConvertTo-Json -Compress
    return
}
if($null -eq $installed -or $installed.Status -ne 'Stopped'){throw 'PJSR_VERIFY_SERVICE_NOT_STOPPED'}
$registry='HKLM:\SYSTEM\CurrentControlSet\Services\'+$service
$scm=Get-ItemProperty -LiteralPath $registry
$command='"{0}" -I -S -B "{1}" {2}' -f (Join-Path $target 'runtime\python\python.exe'),
    (Join-Path $target 'service\host_servizio.py'),$spec.configurationSha256
if($scm.ImagePath -cne $command -or $scm.ObjectName -ine "NT SERVICE\$service" -or $scm.Start -ne 3 -or
   $scm.Type -ne 16 -or $scm.ServiceSidType -ne 3 -or (@($scm.RequiredPrivileges)-join ',') -cne 'SeChangeNotifyPrivilege'){
    throw 'PJSR_VERIFY_SERVICE_CONFIGURATION'
}
Require-Directory $target
Require-Acl $target $true $false
Require-Directory (Join-Path $target 'probe-output')
Require-Acl (Join-Path $target 'probe-output') $true $true
$directories=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
foreach($member in $spec.files){
    $path=Join-Path $target $member.path
    $item=Require-Leaf $path
    if($item.Length -ne $member.bytes -or (Get-FileHash -LiteralPath $item.FullName).Hash -ine $member.sha256){
        throw 'PJSR_VERIFY_INSTALLED_MEMBER_PIN'
    }
    Require-Acl $item.FullName $false $false
    $parent=$item.DirectoryName
    while($parent -ine $target){
        if($directories.Add($parent)){
            Require-Directory $parent
            Require-Acl $parent $true $false
        }
        $parent=Split-Path -Parent $parent
    }
}
$evidence=$null
if($Mode -eq 'Before'){
    if(Test-Path -LiteralPath $resultFile){throw 'PJSR_VERIFY_PREVIOUS_RESULT'}
}else{
    if(!$EarliestUtc -or $EarliestUtc -notmatch 'Z$'){throw 'PJSR_VERIFY_START_TIMESTAMP'}
    $floor=[DateTimeOffset]::Parse($EarliestUtc,[Globalization.CultureInfo]::InvariantCulture)
    $item=Require-Leaf $resultFile
    if($item.Length -gt 16384 -or $item.LastWriteTimeUtc -lt $floor.UtcDateTime){
        throw 'PJSR_VERIFY_STALE_OR_LARGE_RESULT'
    }
    $raw=[IO.File]::ReadAllBytes($item.FullName)
    Confirm-Report ([Text.Encoding]::UTF8.GetString($raw)|ConvertFrom-Json)
    $sha=[Security.Cryptography.SHA256]::Create()
    try{$evidence=[BitConverter]::ToString($sha.ComputeHash($raw)).Replace('-','').ToLowerInvariant()}
    finally{$sha.Dispose()}
    if((Get-FileHash -LiteralPath $item.FullName).Hash -ine $evidence){throw 'PJSR_VERIFY_RESULT_DRIFT'}
    $status=Get-CimInstance -ClassName Win32_Service -Filter "Name='$service'" -ErrorAction Stop
    if($null -eq $status -or $status.State -cne 'Stopped' -or
       $status.ExitCode -ne 0 -or $status.ServiceSpecificExitCode -ne 0){throw 'PJSR_VERIFY_SERVICE_EXIT'}
}
Confirm-Canonical
if((Get-Service -Name $service).Status -ne 'Stopped'){throw 'PJSR_VERIFY_SERVICE_DRIFT'}
[ordered]@{mode=$Mode;utc=[DateTime]::UtcNow.ToString('o');filesVerified=$spec.files.Count;resultSha256=$evidence;
    canonicalUnchanged=$true;serviceStopped=$true;started=$false}|ConvertTo-Json -Compress