param([switch]$PlanOnly,[string]$RecoverNonce,
    [ValidateSet('','RegisterBeforeRecord','SignImageBeforeRecord','StartBeforeReturn')]
    [string]$InterruptAfter='',
    [ValidateSet('arb','rq','deployment','operator')][string]$InterruptRole='arb')
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ine 'DSG-SHARED' -or $PSVersionTable.PSEdition -ne 'Desktop'){throw 'ZTF_INSTALL_HOST'}
$source='O:\BKL046-MARS-ZTF-V9-Installatore-Combinato-Replica-v10-expiry-20261208'
$stageRoot='O:\BKL046-R3-QtBench-Expiry-v10-20261208'
$stagePin='3f0192df05a9c7b1754b8de5d5fbc575fa1a7b9c5cdfbc2d45ab7422d23fef39'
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
    'Journal-Replica.ps1'='d69463be3712918825162170218502235b82585b705a32fd466d3a185a546e80'
    'Custodia-Replica.ps1'='1f22509ce7a62f7a27854107fe7b3a1b018700cf68e1b9e1334f38bd25c40c5e'
    'ReplicaObject.cs'='076c117974afd0b4395d3a2d42e8a7cc2660522b9af7b5789ed27a7918f8084f'
    'Confronta-Acl.ps1'='5fd328fa4b6f6f5c26593671e2a5c007687fa3c0f69ba4f5e40ad5124719528f'
    'Dispaccio-Qt.ps1'='2104d210ed49c7e9d779037cbdcaf2f012d726566529795f3af73c0cebe60e71'
    'Orchestra-Qt.ps1'='3d247566a49544c5dc12a776ced7b03a71998dc102341890f54751cdb2ed3a87'
    'collauda-combinata.py'='aae44094ca9b5f9cf5277f2f835318fad555ffeeca49a5980d65b45dd3f9a7a3'
    'guardiano-qt-replica.py'='5b5aad5f49f37437f0d62bad826753ec96a46b0bb4487908b9761391a07daf77'
    'prepara-piano-qt.py'='2812712450773885f78c1689087797d0d4d102dff8d389441c865643f498cab6'
    'QtFixtureJob.cs'='5f48dc49690bcfa0662282619d66ffb5faa44cb60763788f794819b105d199d0'
    'fixture-pubblico.json'='2ddd5d8cdc07f04894501b0b50b6313304a14031549c75c0314611cc308dd2de'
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
function Read-VerifiedSource([string]$Name){
    $raw=[IO.File]::ReadAllBytes((Join-Path $source $Name))
    $sha=[Security.Cryptography.SHA256]::Create()
    try{$pin=[BitConverter]::ToString($sha.ComputeHash($raw)).Replace('-','').ToLowerInvariant()}
    finally{$sha.Dispose()}
    if($pin -cne $expected[$Name]){throw 'ZTF_INSTALL_READ_SOURCE_PIN'}
    [Text.Encoding]::UTF8.GetString($raw)
}
if('DsgZtfReplicaObject' -as [type]){throw 'ZTF_INSTALL_OBJECT_TYPE_ALREADY_LOADED'}
Add-Type -TypeDefinition (Read-VerifiedSource 'ReplicaObject.cs')
. ([ScriptBlock]::Create((Read-VerifiedSource 'Journal-Replica.ps1')))
. ([ScriptBlock]::Create((Read-VerifiedSource 'Custodia-Replica.ps1')))
. ([ScriptBlock]::Create((Read-VerifiedSource 'Confronta-Acl.ps1')))
. ([ScriptBlock]::Create((Read-VerifiedSource 'Dispaccio-Qt.ps1')))
. ([ScriptBlock]::Create((Read-VerifiedSource 'Orchestra-Qt.ps1')))
if('DsgQtFixtureJob' -as [type]){throw 'ZTF_QT_INSTALL_JOB_TYPE_ALREADY_LOADED'}
Add-Type -TypeDefinition (Read-VerifiedSource 'QtFixtureJob.cs')
Add-QtProtectedInputs ''
if($PlanOnly){
    [ordered]@{mode='plan';roles=@($roles.Keys);sources=$expected.Count;scmChanged=$false} | ConvertTo-Json -Compress
    return
}
$id=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if(!$id.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)){throw 'ZTF_INSTALL_ADMIN_REQUIRED'}
if(@(Get-Process PixInsight -ErrorAction SilentlyContinue).Count){throw 'ZTF_INSTALL_PIXINSIGHT_PRESENT'}
if($RecoverNonce -and $InterruptAfter){throw 'ZTF_INSTALL_RECOVERY_INTERRUPTION'}
if($RecoverNonce -and $RecoverNonce -cnotmatch '^[a-f0-9]{24}$'){throw 'ZTF_INSTALL_RECOVERY_NONCE'}
$nonce=if($RecoverNonce){$RecoverNonce}else{[guid]::NewGuid().ToString('N').Substring(0,24)}
$root=Join-Path $parent $nonce
$journalRoot=Join-Path $root 'journal'
$roleNames=[ordered]@{}
$sids=[ordered]@{}
$installed=[ordered]@{}
$results=[Collections.Generic.List[object]]::new()
$directories=[Collections.Generic.List[object]]::new()
$ownedFiles=[Collections.Generic.List[object]]::new()
$dacl='D:(A;;CCDCLCSWRPWPDTLOCRSDRCWDWO;;;SY)(A;;CCDCLCSWRPWPDTLOCRSDRCWDWO;;;BA)(A;;CCLCRC;;;AU)'
$baseAcl='O:BAG:BAD:P(A;OICI;FA;;;BA)(A;OICI;FA;;;SY)'
$sharedParentAccess='(A;;0x1200a9;;;AU)'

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
    $actual=Get-ZtfReplicaObject $Path $true
    $sections=[Security.AccessControl.AccessControlSections]::Owner -bor [Security.AccessControl.AccessControlSections]::Access
    if(!(Compare-ZtfProtectedAllowAcl $actual.security ($acl.GetSecurityDescriptorSddlForm($sections)))){
        throw 'ZTF_INSTALL_DIRECTORY_ACL'
    }
    $directories.Add($actual)
}
function SharedParent {
    if(!(Test-Path -LiteralPath $parent)){
        DirectoryAcl $parent $sharedParentAccess
        $directories.RemoveAt($directories.Count-1)
    }
    $actual=Get-ZtfReplicaObject $parent $true
    $expectedAcl=[Security.AccessControl.DirectorySecurity]::new()
    $expectedAcl.SetSecurityDescriptorSddlForm($baseAcl+$sharedParentAccess)
    if(!(Compare-ZtfProtectedAllowAcl $actual.security ($expectedAcl.GetSecurityDescriptorSddlForm('Owner,Access')))){
        throw 'ZTF_INSTALL_SHARED_PARENT_ACL'
    }
    $actual
}
function NewFile([string]$Path,[byte[]]$Bytes){
    $handle=[IO.File]::Open($Path,'CreateNew','Write','None')
    try{$handle.Write($Bytes,0,$Bytes.Length);$handle.Flush($true)}
    finally{$handle.Dispose()}
    $ownedFiles.Add((Get-ZtfReplicaObject $Path $false))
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
function InterruptReplica([string]$Checkpoint,[string]$Role){
    if($InterruptAfter -ceq $Checkpoint -and $Role -ceq $InterruptRole){
        $intent=Join-Path $journalRoot ($Role+'-interrupted.json')
        NewFile $intent ([Text.Encoding]::UTF8.GetBytes((@{nonce=$nonce;checkpoint=$Checkpoint;pid=$PID}|ConvertTo-Json -Compress)))
        Stop-Process -Id $PID -Force
        throw 'ZTF_INSTALL_INTERRUPTION_FAILED'
    }
}
function InvokePhase([string]$Role,[string]$Phase,[string]$Pin){
    $name=$roleNames[$Role]
    $previous=$installed[$name]
    $image=Image $Role $Phase $Pin
    [DsgZtfR3ReplicaScm]::Verify($name,$previous,$dacl,4)
    if($previous -cne $image){
        if($Phase -cne 'sign'){throw 'ZTF_INSTALL_UNEXPECTED_PHASE'}
        New-ZtfIntent $journalRoot $nonce $Role 'sign' $image
        $ownedFiles.Add((Get-ZtfReplicaObject (Join-Path $journalRoot ($Role+'-sign.intent.json')) $false))
        [DsgZtfR3ReplicaScm]::SetPhase($name,$previous,$image,4)
        InterruptReplica 'SignImageBeforeRecord' $Role
        $installed[$name]=$image
    }
    $journal=Join-Path $root ($Role+'-'+$Phase)
    NewFile ($journal+'-request.json') ([Text.Encoding]::UTF8.GetBytes((@{name=$name;phase=$Phase;pin=$Pin}|ConvertTo-Json -Compress)))
    [DsgZtfR3ReplicaScm]::SetPhase($name,$image,$image,3)
    try{
        [DsgZtfR3ReplicaScm]::Verify($name,$image,$dacl,3)
        $code=[DsgZtfR3ReplicaScm]::Start($name)
        if($InterruptAfter -ceq 'StartBeforeReturn' -and $Role -ceq $InterruptRole){
            if($code -ne 0){throw ('ZTF_INSTALL_INTERRUPTION_START_NOT_ACCEPTED '+$code)}
            $observed=State $name
            if(!$observed -or $observed.PathName -cne $image -or $observed.StartName -ine ('NT SERVICE\'+$name)){
                throw 'ZTF_INSTALL_INTERRUPTION_START_IDENTITY'
            }
            $acceptance=[ordered]@{nonce=$nonce;phase=$Phase;service=$name;image=$image;nativeStart=$code;
                scmState=$observed.State;scmPid=$observed.ProcessId;requestSha256=(Get-FileHash -LiteralPath ($journal+'-request.json')).Hash}
            NewFile ($journal+'-accepted.json') ([Text.Encoding]::UTF8.GetBytes(($acceptance|ConvertTo-Json -Compress)))
            InterruptReplica 'StartBeforeReturn' $Role
        }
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
$mutexAcl=[Security.AccessControl.MutexSecurity]::new()
$mutexAcl.SetSecurityDescriptorSddlForm('O:BAG:BAD:P(A;;0x1f0001;;;BA)(A;;0x1f0001;;;SY)')
$created=$false
$held=$false
$gate=[Threading.Mutex]::new($false,'Global\DSGZtfR3ReplicaController',[ref]$created,$mutexAcl)
try{
    $actualGate=$gate.GetAccessControl().GetSecurityDescriptorSddlForm('Owner,Access')
    if($actualGate -cne $mutexAcl.GetSecurityDescriptorSddlForm('Owner,Access')){throw 'ZTF_INSTALL_MUTEX_ACL'}
    try{$held=$gate.WaitOne(0)}catch [Threading.AbandonedMutexException]{$held=$true}
    if(!$held){throw 'ZTF_INSTALL_CONTROLLER_ACTIVE'}
    foreach($role in $roles.Keys){
        $roleNames[$role]=Get-ZtfServiceName $nonce $role
        $sids[$role]=ServiceSid $roleNames[$role]
    }
    if($RecoverNonce){
        $expectedJournal=Get-ZtfReplicaObject $journalRoot $true
        $security=[Security.AccessControl.DirectorySecurity]::new()
        $security.SetSecurityDescriptorSddlForm($baseAcl)
        if(!(Compare-ZtfProtectedAllowAcl $expectedJournal.security ($security.GetSecurityDescriptorSddlForm('Owner,Access')))){
            throw 'ZTF_INSTALL_RECOVERY_JOURNAL_ACL'
        }
        $null=SharedParent
        foreach($scope in @($root)){
            $scopeInfo=Get-ZtfReplicaObject $scope $true
            $allowed=[Security.AccessControl.DirectorySecurity]::new()
            $readerRules=($sids.Values | ForEach-Object {"(A;OICI;0x1200a9;;;$_)"}) -join ''
            $allowed.SetSecurityDescriptorSddlForm($baseAcl+$readerRules)
            if(!(Compare-ZtfProtectedAllowAcl $scopeInfo.security ($allowed.GetSecurityDescriptorSddlForm('Owner,Access')))){
                throw 'ZTF_INSTALL_RECOVERY_ANCESTOR_ACL'
            }
        }
        $identityFile=Join-Path $journalRoot 'replica-identity.json'
        $null=Get-ZtfReplicaObject $identityFile $false
        $envelope=Get-Content -LiteralPath $identityFile -Raw | ConvertFrom-Json
        if($envelope.schema -cne 'ZTF_SCM_REPLICA_ROOTS_V1' -or $envelope.nonce -cne $nonce -or
           @($envelope.objects).Count -ne 3){throw 'ZTF_INSTALL_RECOVERY_IDENTITY_ENVELOPE'}
        $rootPaths=@($parent,$root,$journalRoot)
        for($index=0;$index -lt $rootPaths.Count;$index++){
            $record=$envelope.objects[$index]
            $actual=Get-ZtfReplicaObject $rootPaths[$index] $true
            if($record.path -cne $actual.path -or $record.identity -cne $actual.identity -or
               $record.security -cne $actual.security){throw 'ZTF_INSTALL_RECOVERY_ROOT_DRIFT'}
        }
        $jobIntent=Join-Path $journalRoot 'qt-process-intent.json'
        if(Test-Path -LiteralPath $jobIntent){
            $null=Get-ZtfReplicaObject $jobIntent $false
            $jobRecord=Get-Content -LiteralPath $jobIntent -Raw | ConvertFrom-Json
            if($jobRecord.schema -cne 'ZTF_QT_FIXTURE_JOB_INTENT_V1' -or $jobRecord.nonce -cne $nonce -or
               @($jobRecord.objects).Count -ne 7){throw 'ZTF_QT_RECOVERY_JOB_INTENT'}
            foreach($known in $jobRecord.objects){
                $qtPath='O:\BKL046-R3-QtReplica-'+$nonce
                $paths=@($qtPath,(Join-Path $qtPath 'pending'),(Join-Path $qtPath 'state'),
                    (Join-Path $qtPath ('BKL046-R3-QtClaim-'+$nonce)),(Join-Path $qtPath 'service-out'),
                    (Join-Path $qtPath 'control-out'),(Join-Path $qtPath 'observer-vault'))
                if($known.path -cnotin $paths){throw 'ZTF_QT_RECOVERY_WORK_SCOPE'}
                $actual=Get-ZtfReplicaObject $known.path $true
                if($actual.identity -cne $known.identity -or $actual.security -cne $known.security){throw 'ZTF_QT_RECOVERY_WORK_DRIFT'}
            }
            foreach($pair in @(@($jobRecord.controllerPid,$jobRecord.controllerCreation),@($jobRecord.childPid,$jobRecord.childCreation))){
                try{$tracked=[Diagnostics.Process]::GetProcessById([int]$pair[0])}catch [ArgumentException]{$tracked=$null}
                if($tracked){
                    try{
                        if([string]($tracked.StartTime.ToUniversalTime().ToFileTimeUtc()) -ceq [string]$pair[1] -and !$tracked.HasExited){
                            throw 'ZTF_QT_RECOVERY_JOB_STILL_LIVE'
                        }
                    }finally{$tracked.Dispose()}
                }
            }
        }
        $plans=@(foreach($role in $roles.Keys){
            $name=$roleNames[$role]
            $des=Join-Path $root ('roles\'+$role+'\worker.json')
            $signImage=if(Test-Path -LiteralPath $des -PathType Leaf){
                Image $role 'sign' ((Get-FileHash -LiteralPath $des).Hash.ToLowerInvariant())
            }
            $enrollImage=Image $role 'enroll' $expected['commissiona-fixture.cjs']
            $observed=State $name
            $qtIntent=Join-Path $journalRoot 'qt-dispatch-intent.json'
            if($role -ceq 'operator' -and $observed -and (Test-Path -LiteralPath $qtIntent)){
                $null=Get-ZtfReplicaObject $qtIntent $false
                $qt=Get-Content -LiteralPath $qtIntent -Raw | ConvertFrom-Json
                $expectedQt=New-ZtfQtImage $nonce $qt.requestSha256 $qt.pendingIdentity $qt.outputIdentity
                if($qt.schema -cne 'ZTF_QT_SCM_DISPATCH_INTENT_V1' -or $qt.nonce -cne $nonce -or
                   $qt.name -cne $name -or $qt.previous -cne $signImage -or $qt.image -cne $expectedQt -or
                   $qt.imageSha256 -cne (Get-ZtfQtDigest ([Text.Encoding]::UTF8.GetBytes($expectedQt)))){
                    throw 'ZTF_QT_RECOVERY_INTENT'
                }
                if($observed.PathName -ceq $expectedQt){
                    $signIntent=Read-ZtfIntent $journalRoot $nonce $role 'sign'
                    if(!$signIntent -or $signIntent.image -cne $signImage){throw 'ZTF_QT_RECOVERY_SIGN_INTENT'}
                    $previousView=[pscustomobject]@{Name=$observed.Name;StartName=$observed.StartName;PathName=$signImage}
                    $decision=Get-ZtfRecoveryDecision $journalRoot $nonce $role $previousView $enrollImage $signImage
                    $decision.image=$expectedQt
                    $decision
                    continue
                }
            }
            Get-ZtfRecoveryDecision $journalRoot $nonce $role $observed $enrollImage $signImage
        })
        $recovered=@(foreach($decision in $plans){
            $name=$decision.name
            if($decision.action -eq 'DISABLE_STOP_DELETE'){
                [DsgZtfR3ReplicaScm]::Disable($name,$decision.image)
                $state=State $name
                if($state.State -ne 'Stopped' -and $state.AcceptStop){CommandSc @('stop',$name)}
                $null=WaitStopped $name
                CommandSc @('delete',$name)
                if(State $name){throw 'ZTF_INSTALL_DELETE_UNVERIFIED'}
            }
            $decision.action
        })
        [ordered]@{mode='recovery';nonce=$nonce;actions=$recovered;replicaPreserved=$true;serviceStarts=0} |
            ConvertTo-Json -Compress
        return
    }
    if(Test-Path -LiteralPath $root){throw 'ZTF_INSTALL_REPLICA_ROOT_EXISTS'}
$before=(ProductionState) -join ''
$pending=$null
$batch=$null
$audit=$null
$qtEvidence=$null
$hashes=[ordered]@{}
try{
    $read=''
    foreach($role in $roles.Keys){
        $roleNames[$role]='DSGZtfR3'+$roles[$role]+$nonce
        if(State $roleNames[$role]){throw 'ZTF_INSTALL_SERVICE_OCCUPIED'}
        $sids[$role]=ServiceSid $roleNames[$role]
        $read+="(A;OICI;0x1200a9;;;$($sids[$role]))"
    }
    $parentObject=SharedParent
    DirectoryAcl $root $read
    DirectoryAcl $journalRoot ''
    $identity=[ordered]@{schema='ZTF_SCM_REPLICA_ROOTS_V1';nonce=$nonce;objects=@($parentObject)+$directories.ToArray()}
    NewFile (Join-Path $journalRoot 'replica-identity.json') ([Text.Encoding]::UTF8.GetBytes(($identity|ConvertTo-Json -Depth 6 -Compress)))
    foreach($category in 'custody','out','roles'){DirectoryAcl (Join-Path $root $category) $read}
    foreach($role in $roles.Keys){
        $sid=$sids[$role]
        DirectoryAcl (Join-Path $root ('custody\'+$role)) "(A;OICI;0x1301bf;;;$sid)"
        DirectoryAcl (Join-Path $root ('out\'+$role)) ($read+"(A;OICI;0x1301bf;;;$sid)")
        DirectoryAcl (Join-Path $root ('roles\'+$role)) "(A;OICI;0x1200a9;;;$sid)"
    }
    foreach($entry in $expected.GetEnumerator()){
        if($entry.Key -in @('ScmReplica.cs','ReplicaObject.cs','Journal-Replica.ps1','Custodia-Replica.ps1','Confronta-Acl.ps1','Dispaccio-Qt.ps1','Orchestra-Qt.ps1','QtFixtureJob.cs','fixture-pubblico.json')){continue}
        $raw=[IO.File]::ReadAllBytes((Join-Path $source $entry.Key))
        $sha=[Security.Cryptography.SHA256]::Create()
        try{$pin=[BitConverter]::ToString($sha.ComputeHash($raw)).Replace('-','').ToLowerInvariant()}
        finally{$sha.Dispose()}
        if($pin -cne $entry.Value){throw 'ZTF_INSTALL_COPY_PIN'}
        NewFile (Join-Path $root $entry.Key) $raw
    }
    Add-QtProtectedInputs $root
    foreach($role in $roles.Keys){
        $name=$roleNames[$role]
        $image=Image $role 'enroll' $expected['commissiona-fixture.cjs']
        New-ZtfIntent $journalRoot $nonce $role 'register' $image
        $ownedFiles.Add((Get-ZtfReplicaObject (Join-Path $journalRoot ($role+'-register.intent.json')) $false))
        [DsgZtfR3ReplicaScm]::Register($name,$image)
        InterruptReplica 'RegisterBeforeRecord' $role
        $installed[$name]=$image
        CommandSc @('sidtype',$name,'restricted')
        CommandSc @('sdset',$name,$dacl)
        InvokePhase $role 'enroll' $expected['commissiona-fixture.cjs']
        $ownedFiles.Add((Get-ZtfReplicaObject (Join-Path $root ('custody\'+$role+'\fixture.dpapi')) $false))
        $ownedFiles.Add((Get-ZtfReplicaObject (Join-Path $root ('out\'+$role+'\enrolled.json')) $false))
    }
    
    $config=InvokeNode @((Join-Path $root 'prepara-fixture.cjs'),$root,$nonce,(Join-Path $root 'subject.json'))
    $bundle=$config | ConvertFrom-Json
    foreach($role in $roles.Keys){
        foreach($leaf in 'worker.json','policy.json','comment.json','subject.json','trust.json','arb-decision.json','rq-decision.json'){
            $ownedFiles.Add((Get-ZtfReplicaObject (Join-Path $root ('roles\'+$role+'\'+$leaf)) $false))
        }
    }
    foreach($role in $roles.Keys){
        InvokePhase $role 'sign' $bundle.pins.$role
        $matches=@(Get-ChildItem -LiteralPath (Join-Path $root ('out\'+$role)) -File -Filter '*.json' |
            Where-Object Name -Match '^[a-f0-9]{64}\.json$')
        if($matches.Count -ne 1){throw 'ZTF_INSTALL_RECEIPT_COUNT'}
        if(!$batch){$batch=$matches[0].BaseName}
        if($batch -cne $matches[0].BaseName){throw 'ZTF_INSTALL_RECEIPT_BATCH'}
        $hashes[$role]=(Get-FileHash -LiteralPath $matches[0].FullName).Hash
        $ownedFiles.Add((Get-ZtfReplicaObject $matches[0].FullName $false))
    }
    
    $auditRaw=InvokeNode @((Join-Path $root 'verifica-scm-receipts.cjs'),$root,$batch,$bundle.trustSha256,$bundle.subjectSha256)
    $audit=$auditRaw | ConvertFrom-Json
    if(!$audit.bridgeVerified -or !$audit.crossRoleRefused -or !$audit.alteredGrantRefused -or $audit.stateCalls -ne 0 -or
       $audit.authoritySha256 -cne $expected['autorita-sonda.cjs']){throw 'ZTF_INSTALL_BRIDGE_EVIDENCE'}
    foreach($role in $roles.Keys){
        if($audit.receiptHashes.$role -ine $hashes[$role]){throw 'ZTF_INSTALL_BRIDGE_READBACK'}
    }
    $qtEvidence=Invoke-CombinedQt $audit
    foreach($leaf in 'qt-dispatch-intent.json','qt-dispatch-return.json'){
        $ownedFiles.Add((Get-ZtfReplicaObject (Join-Path $journalRoot $leaf) $false))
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
    foreach($role in $roles.Keys){
        $name=$roleNames[$role]
        if($name -and (State $name)){
            $clean=$false
            if(!$pending){$pending='ZTF_INSTALL_RECONCILE_REQUIRED'}
        }
    }
    if($pending){$clean=$false}
    if($clean){
        try{
            $currentParent=Get-ZtfReplicaObject $parent $true
            if($currentParent.identity -cne $parentObject.identity -or $currentParent.security -cne $parentObject.security){
                throw 'ZTF_INSTALL_PARENT_DRIFT'
            }
            if([IO.Path]::GetFullPath($root) -cne ('C:\Program Files\DSG-MARS-ZTF-R3-Lab\'+$nonce)){
                throw 'ZTF_INSTALL_CLEANUP_PATH'
            }
            foreach($known in $directories){
                $actual=Get-ZtfReplicaObject $known.path $true
                if($actual.identity -cne $known.identity -or $actual.security -cne $known.security){
                    throw 'ZTF_INSTALL_DIRECTORY_DRIFT'
                }
            }
            $recorded=@($ownedFiles | ForEach-Object {$_.path})
            foreach($known in $directories){
                foreach($file in Get-ChildItem -LiteralPath $known.path -File -Force){
                    if($file.FullName -cnotin $recorded){throw 'ZTF_INSTALL_UNATTRIBUTED_FILE'}
                }
            }
            foreach($known in $ownedFiles){
                Remove-ZtfReplicaObject $parent $known
            }
            for($i=$directories.Count-1;$i -ge 0;$i--){
                $known=$directories[$i]
                if($known.path -ceq $parent){
                    Remove-ZtfReplicaObject ([IO.Path]::GetDirectoryName($parent)) $known
                }else{Remove-ZtfReplicaObject $parent $known}
            }
        }catch{
            $clean=$false
            if(!$pending){$pending=$_.Exception.Message}
        }
    }
    $same=$before -ceq ((ProductionState) -join '')
    if(!$same -and !$pending){$pending='ZTF_INSTALL_PRODUCTION_CONFIGURATION_DRIFT'}
    [ordered]@{host=$env:COMPUTERNAME;nonce=$nonce;status=$(if($pending){'INCOMPLETE'}else{'PASSED'});
        phases=$results.ToArray();batch=$batch;receiptHashes=$hashes;authorityReadback=$audit;combinedQt=$qtEvidence;cleanupVerified=$clean;
        productionServicesUnchanged=$same;error=$pending;admissionRequested=$false;
        pixInsightStarted=$false} | ConvertTo-Json -Depth 7
    if($pending){throw $pending}
}

}finally{
    if($held){$gate.ReleaseMutex()}
    $gate.Dispose()
}