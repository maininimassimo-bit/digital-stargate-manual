param([switch]$PlanOnly)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ine 'DSG-SHARED' -or $PSVersionTable.PSEdition -ne 'Desktop'){throw 'ZTF_INSTALL_HOST'}
$source='O:\BKL046-MARS-ZTF-V9-Installatore-SCM-R3-v2-20261208'
$parent='C:\Program Files\DSG-MARS-ZTF-R3-Lab'
$runtime='C:\Program Files\DSG-MARS-v12-Signer'
$py=Join-Path $runtime 'python\python.exe'
$node=Join-Path $runtime 'node.exe'
$sc='C:\Windows\System32\sc.exe'
$expected=[ordered]@{
    'prepara-ricevute.cjs'='604e839ac1166a0c696c0e4ede135d401b977007d8acbc5ffbc30bd546eab825'
    'firma-vincolata.cjs'='dbbad140991c95ecc982c477d34b3aa3d22b09e38104898bba578679a62e07ab'
    'pubblica-ricevuta.cjs'='1f9deb38cc4bd4b5bf1d1aef33e97b254e085604128515facacd7445a450a72c'
    'adattatore-firma.cjs'='ad130051ed289e9a98b5013950e87a60ad884bd4509f9112bd107e471e85914a'
    'custodia-dpapi.cjs'='fd3654e63bc964d68af9db2d2024a4a37bb6de9a087b864d146b6f569ab2f9fc'
    'servizio-firma.cjs'='7ebc2c4e6359b4cade6e03ba4e1ae7785033bc1c8a3bb9f159ed395e9ea54ab4'
    'esegui-firma.cjs'='58b4e07fb70fa7e4ff0a623ce6880fa72f6ee6a27ff9efb01759262853303d38'
    'worker-scm.py'='a3cb003d37f948f12ba43da98a5196d84bfa162694be85eb9e8f99d243f639f7'
    'commissiona-fixture.cjs'='6df56005de8739e9824c06b285503b00c8a2712874dc8d0bd118b9a0b69001f0'
    'prepara-fixture.cjs'='4846631259c0b8e65e6bbe3a118b4511d9b1d2edf05d51a4aabb01e5accb6082'
    'ScmReplica.cs'='d7ecd345feb465ae0bc3ed920d0fc286b0e26baf546b506c1fe03c86b1ee6ccc'
    'autorita-sonda.cjs'='fdc8cf7467293ca4c77a665034c53c3daa2d04bce7609f41917a1296c95b4960'
    'verifica-scm-receipts.cjs'='b913665040d2449172ff79c88c232434299805d7ae382c95691453b0a9cff67b'
    'subject.json'='fbce844c1f50bee0805ffdd030840171926cdf7187f9b8df0b2cc9564d23059b'
}
foreach($entry in $expected.GetEnumerator()){
    if((Get-FileHash -LiteralPath (Join-Path $source $entry.Key)).Hash -ine $entry.Value){throw 'ZTF_INSTALL_SOURCE_PIN'}
}
foreach($tuple in @(@($py,'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'),
                     @($node,'b29e0c4f4f9ebcd1aabc5824a0ac8993b407733c3531d6f486bcc0f39051c484'))){
    if((Get-FileHash -LiteralPath $tuple[0]).Hash -ine $tuple[1]){throw 'ZTF_INSTALL_RUNTIME_PIN'}
}
$roles=[ordered]@{arb='Arb';rq='Rq';deployment='Dep';operator='Op'}

$helperBytes=[IO.File]::ReadAllBytes((Join-Path $source 'ScmReplica.cs'))
$sha=[Security.Cryptography.SHA256]::Create()
try{$helperHash=[BitConverter]::ToString($sha.ComputeHash($helperBytes)).Replace('-','').ToLowerInvariant()}
finally{$sha.Dispose()}
if($helperHash -cne $expected['ScmReplica.cs']){throw 'ZTF_INSTALL_READ_HELPER_PIN'}
$helper=[Text.Encoding]::UTF8.GetString($helperBytes)
if('DsgZtfR3ReplicaScm' -as [type]){throw 'ZTF_INSTALL_SCM_TYPE_ALREADY_LOADED'}
Add-Type -TypeDefinition $helper
if($PlanOnly){
    [ordered]@{mode='plan';roles=@($roles.Keys);sources=$expected.Count;scmChanged=$false} | ConvertTo-Json -Compress
    return
}
$id=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if(!$id.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ZTF_INSTALL_ADMIN_REQUIRED'}
if(@(Get-Process PixInsight -ErrorAction SilentlyContinue).Count){throw 'ZTF_INSTALL_PIXINSIGHT_PRESENT'}
if(Test-Path -LiteralPath $parent){throw 'ZTF_INSTALL_REPLICA_ROOT_EXISTS'}
$nonce=[guid]::NewGuid().ToString('N').Substring(0,24)
$root=Join-Path $parent $nonce
$roleNames=[ordered]@{}
$sids=[ordered]@{}
$installed=[ordered]@{}
$results=[Collections.Generic.List[object]]::new()
$directories=[Collections.Generic.List[string]]::new()
$dacl='D:(A;;CCDCLCSWRPWPDTLOCRSDRCWDWO;;;SY)(A;;CCDCLCSWRPWPDTLOCRSDRCWDWO;;;BA)(A;;CCLCRC;;;AU)'
$baseAcl='O:BAG:BAD:P(A;OICI;FA;;;BA)(A;OICI;FA;;;SY)'

function ServiceSid([string]$Name){
    $sha=[Security.Cryptography.SHA1]::Create()
    try{$bytes=$sha.ComputeHash([Text.Encoding]::Unicode.GetBytes($Name.ToUpperInvariant()))}
    finally{$sha.Dispose()}
    'S-1-5-80-'+((0..4 | ForEach-Object {[BitConverter]::ToUInt32($bytes,4*$_)}) -join '-')
}
function State([string]$Name){
    Get-CimInstance Win32_Service -Filter ("Name='"+$Name+"'")
}
function CommandSc([string[]]$Arguments){
    & $sc @Arguments | Out-Null
    if($LASTEXITCODE -ne 0){throw ('ZTF_INSTALL_SC '+$Arguments[0]+' code '+$LASTEXITCODE)}
}
function DirectoryAcl([string]$Path,[string]$Extra){
    if(Test-Path -LiteralPath $Path){throw 'ZTF_INSTALL_DIRECTORY_OCCUPIED'}
    $acl=[Security.AccessControl.DirectorySecurity]::new()
    $acl.SetSecurityDescriptorSddlForm($baseAcl+$Extra)
    $null=[IO.Directory]::CreateDirectory($Path,$acl)
    $directories.Add($Path)
    if((Get-Acl -LiteralPath $Path).AreAccessRulesProtected -ne $true){throw 'ZTF_INSTALL_ACL_NOT_PROTECTED'}
}
function NewFile([string]$Path,[byte[]]$Bytes){
    $handle=[IO.File]::Open($Path,'CreateNew','Write','None')
    try{$handle.Write($Bytes,0,$Bytes.Length);$handle.Flush($true)}
    finally{$handle.Dispose()}
}
function InvokeNode([string[]]$Arguments){
    $info=[Diagnostics.ProcessStartInfo]::new()
    $info.FileName=$node
    $info.Arguments=($Arguments | ForEach-Object {
        if($_.Contains('"') -or $_.EndsWith('\')){throw 'ZTF_INSTALL_NODE_ARGUMENT'}
        '"'+$_+'"'
    }) -join ' '
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.RedirectStandardOutput=$true
    $info.RedirectStandardError=$true
    $info.EnvironmentVariables.Clear()
    $info.EnvironmentVariables['SystemRoot']='C:\Windows'
    $info.EnvironmentVariables['WINDIR']='C:\Windows'
    $process=[Diagnostics.Process]::Start($info)
    try{
        $stdout=$process.StandardOutput.ReadToEndAsync()
        $stderr=$process.StandardError.ReadToEndAsync()
        if(!$process.WaitForExit(25000)){
            $process.Kill()
            $process.WaitForExit()
            throw 'ZTF_INSTALL_NODE_TIMEOUT'
        }
        if($process.ExitCode -ne 0 -or $stderr.GetAwaiter().GetResult()){throw 'ZTF_INSTALL_NODE_RESULT'}
        $stdout.GetAwaiter().GetResult()
    }finally{$process.Dispose()}
}
function Image([string]$Role,[string]$Phase,[string]$Pin){
    if($Pin -cnotmatch '^[a-f0-9]{64}$'){throw 'ZTF_INSTALL_DESCRIPTOR_PIN'}
    $name=$roleNames[$Role]
    $sid=$sids[$Role]
    $worker=(Join-Path $root 'worker-scm.py').Replace('\','/')
    $workerPin=$expected['worker-scm.py']
    $code="from pathlib import Path;import hashlib;p=Path('$worker');b=p.read_bytes();assert hashlib.sha256(b).hexdigest()=='$workerPin';exec(compile(b,str(p),'exec'),{'__file__':str(p),'__name__':'__main__','SEALED_SCM_WORKER':b})"
    '"'+$py+'" -I -S -B -c "'+$code+'" '+$Role+' '+$nonce+' '+$name+' '+$sid+' '+$Phase+' '+$Pin
}
function WaitStopped([string]$Name){
    $deadline=[DateTime]::UtcNow.AddSeconds(35)
    do{
        $state=State $Name
        if(!$state){throw 'ZTF_INSTALL_SERVICE_LOST'}
        if($state.State -eq 'Stopped' -and !$state.ProcessId){return $state}
        Start-Sleep -Milliseconds 200
    }while([DateTime]::UtcNow -lt $deadline)
    throw 'ZTF_INSTALL_STOP_TIMEOUT'
}
function InvokePhase([string]$Role,[string]$Phase,[string]$Pin){
    $name=$roleNames[$Role]
    $previous=$installed[$name]
    $image=Image $Role $Phase $Pin
    [DsgZtfR3ReplicaScm]::Verify($name,$previous,$dacl,4)
    if($previous -cne $image){
        [DsgZtfR3ReplicaScm]::SetPhase($name,$previous,$image,4)
        $installed[$name]=$image
    }
    $journal=Join-Path $root ($Role+'-'+$Phase)
    NewFile ($journal+'-request.json') ([Text.Encoding]::UTF8.GetBytes((@{name=$name;phase=$Phase;pin=$Pin}|ConvertTo-Json -Compress)))
    [DsgZtfR3ReplicaScm]::SetPhase($name,$image,$image,3)
    try{
        [DsgZtfR3ReplicaScm]::Verify($name,$image,$dacl,3)
        $code=[DsgZtfR3ReplicaScm]::Start($name)
        NewFile ($journal+'-return.json') ([Text.Encoding]::UTF8.GetBytes((@{winError=$code}|ConvertTo-Json -Compress)))
    }finally{
        [DsgZtfR3ReplicaScm]::Disable($name,$image)
    }
    $state=WaitStopped $name
    $results.Add([pscustomobject]@{role=$Role;phase=$Phase;start=$code;exit=$state.ExitCode;serviceExit=$state.ServiceSpecificExitCode})
    if($code -ne 0 -or $state.ExitCode -ne 0){throw ("ZTF_INSTALL_PHASE_STATUS $Role $Phase $code $($state.ExitCode) $($state.ServiceSpecificExitCode)")}
    [DsgZtfR3ReplicaScm]::Verify($name,$image,$dacl,4)
}
function ProductionState {
    @(Get-CimInstance Win32_Service -Filter "Name='DSGMarsV12Arb' OR Name='DSGMarsV12Rq' OR Name='DSGMarsV12Mandate' OR Name='DSGMarsV13Operator' OR Name='DSGMarsPjsrIssuer'" |
      Sort-Object Name | Select-Object Name,PathName,StartName,StartMode,State,ProcessId | ConvertTo-Json -Compress)
}
$before=(ProductionState) -join ''
$pending=$null
$batch=$null
$audit=$null
$hashes=[ordered]@{}
try{
    $read=''
    foreach($role in $roles.Keys){
        $roleNames[$role]='DSGZtfR3'+$roles[$role]+$nonce
        if(State $roleNames[$role]){throw 'ZTF_INSTALL_SERVICE_OCCUPIED'}
        $sids[$role]=ServiceSid $roleNames[$role]
        $read+="(A;OICI;0x1200a9;;;$($sids[$role]))"
    }
    DirectoryAcl $parent $read
    DirectoryAcl $root $read
    foreach($category in 'custody','out','roles'){DirectoryAcl (Join-Path $root $category) $read}
    foreach($role in $roles.Keys){
        $sid=$sids[$role]
        DirectoryAcl (Join-Path $root ('custody\'+$role)) "(A;OICI;0x1301bf;;;$sid)"
        DirectoryAcl (Join-Path $root ('out\'+$role)) ($read+"(A;OICI;0x1301bf;;;$sid)")
        DirectoryAcl (Join-Path $root ('roles\'+$role)) "(A;OICI;0x1200a9;;;$sid)"
    }
    foreach($entry in $expected.GetEnumerator()){
        if($entry.Key -eq 'ScmReplica.cs'){continue}
        $raw=[IO.File]::ReadAllBytes((Join-Path $source $entry.Key))
        $sha=[Security.Cryptography.SHA256]::Create()
        try{$pin=[BitConverter]::ToString($sha.ComputeHash($raw)).Replace('-','').ToLowerInvariant()}
        finally{$sha.Dispose()}
        if($pin -cne $entry.Value){throw 'ZTF_INSTALL_COPY_PIN'}
        NewFile (Join-Path $root $entry.Key) $raw
    }
    foreach($role in $roles.Keys){
        $name=$roleNames[$role]
        $image=Image $role 'enroll' $expected['commissiona-fixture.cjs']
        [DsgZtfR3ReplicaScm]::Register($name,$image)
        $installed[$name]=$image
        CommandSc @('sidtype',$name,'restricted')
        CommandSc @('sdset',$name,$dacl)
        InvokePhase $role 'enroll' $expected['commissiona-fixture.cjs']
    }
    
    $config=InvokeNode @((Join-Path $root 'prepara-fixture.cjs'),$root,$nonce,(Join-Path $root 'subject.json'))
    $bundle=$config | ConvertFrom-Json
    foreach($role in $roles.Keys){
        InvokePhase $role 'sign' $bundle.pins.$role
        $matches=@(Get-ChildItem -LiteralPath (Join-Path $root ('out\'+$role)) -File -Filter '*.json' |
            Where-Object Name -Match '^[a-f0-9]{64}\.json$')
        if($matches.Count -ne 1){throw 'ZTF_INSTALL_RECEIPT_COUNT'}
        if(!$batch){$batch=$matches[0].BaseName}
        if($batch -cne $matches[0].BaseName){throw 'ZTF_INSTALL_RECEIPT_BATCH'}
        $hashes[$role]=(Get-FileHash -LiteralPath $matches[0].FullName).Hash
    }
    
    $auditRaw=InvokeNode @((Join-Path $root 'verifica-scm-receipts.cjs'),$root,$batch,$bundle.trustSha256,$bundle.subjectSha256)
    $audit=$auditRaw | ConvertFrom-Json
    if(!$audit.bridgeVerified -or !$audit.crossRoleRefused -or !$audit.alteredGrantRefused -or $audit.stateCalls -ne 0 -or
       $audit.authoritySha256 -cne $expected['autorita-sonda.cjs']){throw 'ZTF_INSTALL_BRIDGE_EVIDENCE'}
    foreach($role in $roles.Keys){
        if($audit.receiptHashes.$role -ine $hashes[$role]){throw 'ZTF_INSTALL_BRIDGE_READBACK'}
    }
}catch{
    $pending=$_.Exception.Message
}finally{
    $clean=$true
    foreach($name in $installed.Keys){
        try{
            [DsgZtfR3ReplicaScm]::Disable($name,$installed[$name])
            $state=State $name
            if($state.State -ne 'Stopped' -and $state.AcceptStop){CommandSc @('stop',$name)}
            $null=WaitStopped $name
            CommandSc @('delete',$name)
            if(State $name){throw 'ZTF_INSTALL_DELETE_UNVERIFIED'}
        }catch{
            $clean=$false
            if(!$pending){$pending=$_.Exception.Message}
        }
    }
    if($clean){
        try{
            if([IO.Path]::GetFullPath($root) -cne ('C:\Program Files\DSG-MARS-ZTF-R3-Lab\'+$nonce)){
                throw 'ZTF_INSTALL_CLEANUP_PATH'
            }
            for($i=$directories.Count-1;$i -ge 0;$i--){
                $directory=$directories[$i]
                if($directory -cne $parent -and !($directory+'\').StartsWith($root+'\',[StringComparison]::OrdinalIgnoreCase)){
                    throw 'ZTF_INSTALL_CLEANUP_SCOPE'
                }
                $item=Get-Item -LiteralPath $directory -Force
                if($item.Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'ZTF_INSTALL_CLEANUP_REPARSE'}
                foreach($file in Get-ChildItem -LiteralPath $directory -File -Force){
                    Remove-Item -LiteralPath $file.FullName -Force
                }
                [IO.Directory]::Delete($directory,$false)
            }
        }catch{
            $clean=$false
            if(!$pending){$pending=$_.Exception.Message}
        }
    }
    $same=$before -ceq ((ProductionState) -join '')
    if(!$same -and !$pending){$pending='ZTF_INSTALL_PRODUCTION_CONFIGURATION_DRIFT'}
    [ordered]@{host=$env:COMPUTERNAME;nonce=$nonce;status=$(if($pending){'INCOMPLETE'}else{'PASSED'});
        phases=$results.ToArray();batch=$batch;receiptHashes=$hashes;authorityReadback=$audit;cleanupVerified=$clean;
        productionServicesUnchanged=$same;error=$pending;admissionRequested=$false;
        pixInsightStarted=$false} | ConvertTo-Json -Depth 7
    if($pending){throw $pending}
}
