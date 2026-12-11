$ErrorActionPreference='Stop'
$base='O:\BKL046-MARS-ZTF-V9-SCM-Avvio-Verificato-20261208'
function Need($Condition,$Code) {if (!$Condition) {throw $Code}}
function Query($Name) {Get-CimInstance Win32_Service -Filter ("Name='"+$Name+"'")}
Need ($env:COMPUTERNAME -ieq 'DSG-SHARED') 'ZTF_SCM_HOST'
$identity=[Security.Principal.WindowsIdentity]::GetCurrent()
$principal=[Security.Principal.WindowsPrincipal]::new($identity)
Need ($principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) 'ZTF_SCM_ADMIN_REQUIRED'
Need ((Get-Process -Id $PID).SessionId -gt 0) 'ZTF_SCM_DESKTOP'
$canonical='HKLM:\SYSTEM\CurrentControlSet\Services\DSGMarsV13Operator'
Need ((Get-Service DSGMarsV13Operator).Status -eq 'Stopped' -and
    (Get-ItemPropertyValue -LiteralPath $canonical -Name Start) -eq 4 -and
    !@(Get-Process PixInsight -ErrorAction SilentlyContinue).Count) 'ZTF_SCM_CANONICAL_STATE'

$tag=[guid]::NewGuid().ToString('N').Substring(0,12)
$name="DsgZtfSondaLab$tag"
$root=Join-Path 'C:\Program Files' "DSG-ZTF-SondaLab-$tag"
$report=Join-Path $base "riscontro-SCM-$tag.json"
$manifest=Join-Path $base 'dist-pins.json'
$manifestBytes=[IO.File]::ReadAllBytes($manifest)
$sha=[Security.Cryptography.SHA256]::Create()
try{$manifestHash=[BitConverter]::ToString($sha.ComputeHash($manifestBytes)).Replace('-','')}finally{$sha.Dispose()}
Need ($manifestHash -ceq 'A6125620DC804DD20F8A70A7E1D6BFDB791E93B624FC44755BA1825D7838AC5E') 'ZTF_SCM_MANIFEST'
$files=ConvertFrom-Json -InputObject ([Text.Encoding]::UTF8.GetString($manifestBytes))
$runtime='C:\Program Files\DSG-MARS-v12-Signer'
$py=Join-Path $runtime 'python\python.exe'
$entry=Join-Path $root 'collauda-sessione-zero.py'
Need ((Get-FileHash -LiteralPath $py).Hash -ieq 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d') 'ZTF_SCM_PYTHON_HASH'
Need (!(Query $name) -and !(Test-Path -LiteralPath $root) -and !(Test-Path -LiteralPath $report)) 'ZTF_SCM_COLLISION'
$sc=Join-Path $env:SystemRoot 'System32\sc.exe'
$icacls=Join-Path $env:SystemRoot 'System32\icacls.exe'
$ownerAcl=[Security.AccessControl.DirectorySecurity]::new()
$ownerAcl.SetSecurityDescriptorSddlForm('O:BAG:BAD:P(A;OICI;FA;;;BA)(A;OICI;FA;;;SY)')
$record=[ordered]@{service=$name;root=$root;qualified=$false;deleted=$false;stage='stage';processExit=$null;serviceResult=$null;recovery=$null}
$created=$false
$directoryCreated=$false
try {
    $null=[IO.Directory]::CreateDirectory($root,$ownerAcl)
    $directoryCreated=$true
    foreach($item in $files) {
        Need ($item.name -cmatch '^[a-zA-Z0-9_-]+\.(py|cs)$') 'ZTF_SCM_MEMBER'
        $source=Join-Path $base $item.name
        $target=Join-Path $root $item.name
        Need ((Get-FileHash -LiteralPath $source).Hash -ceq $item.hash) 'ZTF_SCM_MEMBER_HASH'
        [IO.File]::Copy($source,$target,$false)
        Need ((Get-FileHash -LiteralPath $target).Hash -ceq $item.hash) 'ZTF_SCM_INSTALLED_HASH'
    }
    if (!('DsgZtfSondaLabScm' -as [type])) {Add-Type -Path (Join-Path $root 'ScmLab.cs')}
    $cmd='"'+$py+'" -I -S -B "'+$entry+'" service '+$name
    $record.stage='register'
    [DsgZtfSondaLabScm]::Register($name,$cmd,'NT SERVICE\'+$name)
    $created=$true
    & $sc sidtype $name restricted | Out-Null
    Need ($LASTEXITCODE -eq 0) 'ZTF_SCM_SIDTYPE'
    $sid=[Security.Principal.NTAccount]::new('NT SERVICE',$name).Translate([Security.Principal.SecurityIdentifier]).Value
    & $icacls $root /grant ('*{0}:(OI)(CI)(RX)' -f $sid) | Out-Null
    Need ($LASTEXITCODE -eq 0) 'ZTF_SCM_ROOT_ACL'
    $resultAcl=[Security.AccessControl.DirectorySecurity]::new()
    $resultAcl.SetSecurityDescriptorSddlForm("O:BAG:BAD:P(A;OICI;FA;;;BA)(A;OICI;FA;;;SY)(A;OICI;0x1301bf;;;$sid)")
    Need ((Get-FileHash -LiteralPath (Join-Path $base 'verifica-acl.ps1')).Hash -ceq '24CF519ECBCABE1E531DAA3BB360D61EFAA668990C5F4307B3D6F531CDE6CFC7') 'ZTF_SCM_ACL_MODULE'
    . ([scriptblock]::Create([IO.File]::ReadAllText((Join-Path $base 'verifica-acl.ps1'))))
    $logon=(& "$env:SystemRoot\System32\whoami.exe" /logonid | Out-String).Trim()
    Need ($LASTEXITCODE -eq 0 -and $logon -match '^S-1-5-5-[0-9]+-[0-9]+$') 'ZTF_SCM_LOGON'
    foreach ($role in 'pending','consumed'){
        $security=[Security.AccessControl.DirectorySecurity]::new()
        $security.SetSecurityDescriptorSddlForm('O:BAG:BA'+(Get-OrientationAclSpec -Role $role -ControllerSid $logon -ServiceSid $sid))
        $null=[IO.Directory]::CreateDirectory((Join-Path $root $role),$security)
    }
    $result=Join-Path $root 'result'
    $null=[IO.Directory]::CreateDirectory($result,$resultAcl)
    & $sc config $name start= demand | Out-Null
    Need ($LASTEXITCODE -eq 0 -and (Query $name).StartMode -eq 'Manual') 'ZTF_SCM_MANUAL'
    $record.stage='controller'
    $psi=[Diagnostics.ProcessStartInfo]::new()
    $psi.FileName=$py
    $psi.Arguments='-I -S -B "'+$entry+'" controller '+$name
    $psi.UseShellExecute=$false
    $psi.CreateNoWindow=$true
    $psi.RedirectStandardOutput=$true
    $psi.RedirectStandardError=$true
    $controller=[Diagnostics.Process]::Start($psi)
    try{
        $stdout=$controller.StandardOutput.ReadToEndAsync()
        $stderr=$controller.StandardError.ReadToEndAsync()
        Need ($controller.WaitForExit(48000)) 'ZTF_SCM_CONTROLLER_TIMEOUT'
        $record.processExit=$controller.ExitCode
        if($stdout.Result){$record.serviceResult=$stdout.Result|ConvertFrom-Json}
        if($stderr.Result){$record.controllerError=$stderr.Result}
        foreach($leaf in 'error.json','complete.json','cancelled.json'){
            $observed=Join-Path $result $leaf
            if(Test-Path -LiteralPath $observed -PathType Leaf){$record[$leaf]=[IO.File]::ReadAllText($observed)|ConvertFrom-Json}
        }
        Need ($controller.ExitCode -eq 0 -and $record.serviceResult.session -eq 0 -and
            $record.serviceResult.restricted -and $record.serviceResult.bothPeerHandlesVerified -and
            $record.serviceResult.bothPipeDirectionsVerified -and $record.serviceResult.dpapiRoundTrip -and
            $record.serviceResult.actualStopDuringAccept -and $record.serviceResult.servicePendingRead -and
            $record.serviceResult.servicePendingWriteDenied -and $record.serviceResult.serviceConsumptionCreated -and
            $record.serviceResult.scmImagePinVerified -and $record.serviceResult.foreignPipePeerRefused -and
            $record.serviceResult.threeProcessHandles -and $record.serviceResult.terminateRightDenied -and
            $record.serviceResult.originalProcessDaclsRestored -and
            $record.serviceResult.startWithVerifiedImage -and $record.serviceResult.repeatedStartRefused -and
            $record.serviceResult.mismatchedStartRefused) 'ZTF_SCM_CONTROLLER'
    }finally{
        if(!$controller.HasExited){$controller.Kill();$null=$controller.WaitForExit(3000)}
        $controller.Dispose()
    }
    $record.stage='verified'
    $record.qualified=$true
}catch{
    $record.error=$_.Exception.Message
}finally{
    if($created){
        try {
            $s=Query $name
            if($s -and $s.State -ne 'Stopped'){& $sc stop $name | Out-Null}
            $timeout=[DateTime]::UtcNow.AddSeconds(12)
            do{
                $s=Query $name
                if (!$s -or ($s.State -eq 'Stopped' -and !$s.ProcessId)){break}
                Start-Sleep -Milliseconds 150
            }while([DateTime]::UtcNow -lt $timeout)
            if($s -and $s.State -ne 'Stopped'){throw 'ZTF_SCM_CLEANUP_ACTIVE'}
            if($s){
                if($s.ExitCode){$record.scmExit=$s.ExitCode}
                & $sc delete $name | Out-Null
                Need ($LASTEXITCODE -eq 0) 'ZTF_SCM_CLEANUP_FAILED'
            }
            $record.deleted=$true
        }catch{$record.recovery=$_.Exception.Message}
    }
    if($directoryCreated -and (!$created -or $record.deleted)){
        $resolved=[IO.Path]::GetFullPath($root)
        Need ($resolved -ceq ('C:\Program Files\DSG-ZTF-SondaLab-'+$tag)) 'ZTF_SCM_CLEANUP_ROOT'
        try{
            # Delete only the fixed files written by this test. Never recurse through an unexpected node.
            $paths=@($files | ForEach-Object {Join-Path $root $_.name})
            $paths+=Join-Path $root 'config.json'
            $paths+=Join-Path $root 'config.pending'
            foreach($leaf in 'ready','complete','error','waiting','cancelled'){
                foreach($ext in 'json','pending'){$paths+=Join-Path (Join-Path $root 'result') "$leaf.$ext"}
            }
            foreach($path in $paths){
                if(Test-Path -LiteralPath $path -PathType Leaf){[IO.File]::Delete($path)}
            }
            $resultDirectory=Join-Path $root 'result'
            if(Test-Path -LiteralPath $resultDirectory -PathType Container){[IO.Directory]::Delete($resultDirectory)}
            foreach ($pair in @(@('pending','request.json'),@('consumed','attempt.json'))){
                $dir=Join-Path $root $pair[0]
                $leaf=Join-Path $dir $pair[1]
                if (Test-Path -LiteralPath $leaf -PathType Leaf){[IO.File]::Delete($leaf)}
                if (Test-Path -LiteralPath $dir -PathType Container){[IO.Directory]::Delete($dir)}
            }
            [IO.Directory]::Delete($root)
        }catch{$record.recovery=$_.Exception.Message}
    }
    $record.canonicalStillDisabled=(Get-Service DSGMarsV13Operator).Status -eq 'Stopped' -and
        (Get-ItemPropertyValue -LiteralPath $canonical -Name Start) -eq 4
    $record.pixInsightClosed=!@(Get-Process PixInsight -ErrorAction SilentlyContinue).Count
    $json=$record|ConvertTo-Json -Depth 7
    $out=[IO.File]::Open($report,'CreateNew','Write','None')
    try{
        $bytes=[Text.Encoding]::UTF8.GetBytes($json)
        $out.Write($bytes,0,$bytes.Length)
        $out.Flush($true)
    }finally{$out.Dispose()}
    $json
    "Riscontro = $report"
}
