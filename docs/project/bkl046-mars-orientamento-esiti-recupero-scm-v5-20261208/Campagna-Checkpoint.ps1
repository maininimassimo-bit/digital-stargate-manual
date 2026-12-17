param([string]$Report)
$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$base='C:\Program Files\DSG-MARS-ZTF-R3-Lab'
$p='O:\BKL046-MARS-ZTF-V9-Installatore-SCM-R3-v5-20261208\Collauda-Firma-SCM.ps1'
$ps='C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe'
$child=@"
`$ErrorActionPreference='Stop'
`$ProgressPreference='SilentlyContinue'
`$raw=[IO.File]::ReadAllBytes('$p')
`$sha=[Security.Cryptography.SHA256]::Create()
try{`$pin=[BitConverter]::ToString(`$sha.ComputeHash(`$raw)).Replace('-','').ToLowerInvariant()}
finally{`$sha.Dispose()}
if(`$pin -cne 'dc2e413fa4583b241c1ebed4602ed3e92464b2eb08aabecee3629e777f0ac40b'){throw 'ZTF_INSTALLER_PIN'}
`$script=[ScriptBlock]::Create([Text.Encoding]::UTF8.GetString(`$raw))
"@
function RunChild([string]$Code,[string]$Label){
    $encoded=[Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($Code))
    $info=[Diagnostics.ProcessStartInfo]::new()
    $info.FileName=$ps
    $info.Arguments='-NoProfile -NonInteractive -EncodedCommand '+$encoded
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.RedirectStandardOutput=$true
    $info.RedirectStandardError=$true
    $run=[Diagnostics.Process]::Start($info)
    try{
        $stdout=$run.StandardOutput.ReadToEndAsync()
        $stderr=$run.StandardError.ReadToEndAsync()
        if(!$run.WaitForExit(300000)){throw ('ZTF_TEST_CHILD_TIMEOUT pid='+$run.Id)}
        $out=$stdout.GetAwaiter().GetResult()
        $err=$stderr.GetAwaiter().GetResult()
        $out | Out-File -LiteralPath ($Report+'.'+$Label+'.out') -Encoding utf8 -NoClobber
        $err | Out-File -LiteralPath ($Report+'.'+$Label+'.err') -Encoding utf8 -NoClobber
        [pscustomobject]@{code=$run.ExitCode;pid=$run.Id;stdout=$out;stderr=$err}
    }finally{$run.Dispose()}
}
$checks=[Collections.Generic.List[object]]::new()
$nominal=$null
try{
    $previous='16d9192da5b34609821daf8e'
    $previousRoot=Join-Path $base $previous
    $logRoot='O:\BKL046-MARS-ZTF-V9-Installatore-SCM-R3-v4-20261208\riscontro-v4-interruzioni-ef90507716424d3ca2fd0ab51eb065e9.json'
    $marker=Join-Path $previousRoot 'journal\arb-interrupted.json'
    $row=Get-Content -LiteralPath $marker -Raw | ConvertFrom-Json
    $recover=Get-Content -LiteralPath ($logRoot+'.RegisterBeforeRecord-recover.out') -Raw | ConvertFrom-Json
    if($row.nonce -cne $previous -or $row.checkpoint -cne 'RegisterBeforeRecord' -or
       $recover.nonce -cne $previous -or 'DISABLE_STOP_DELETE' -notin $recover.actions -or $recover.serviceStarts -ne 0 -or
       @(Get-CimInstance Win32_Service -Filter ("Name LIKE 'DSGZtfR3%"+$previous+"'")).Count){throw 'ZTF_TEST_PREVIOUS_EVIDENCE'}
    $checks.Add([pscustomobject]@{checkpoint='RegisterBeforeRecord';nonce=$previous;markerSha256=(Get-FileHash -LiteralPath $marker).Hash;
        actions=$recover.actions;serviceStartsDuringRecovery=0;replicaPreserved=$true;source='reconciled prior controller observation'})
    foreach($check in 'SignImageBeforeRecord','StartBeforeReturn'){
        $before=@(Get-ChildItem -LiteralPath $base -Directory | Select-Object -ExpandProperty Name)
        $test=RunChild ($child+[Environment]::NewLine+"& `$script -InterruptAfter '$check' -InterruptRole arb") $check
        $after=@(Get-ChildItem -LiteralPath $base -Directory | Where-Object Name -NotIn $before)
        if($after.Count -ne 1 -or $test.code -eq 0){throw ('ZTF_TEST_INTERRUPTION_NOT_PROVEN '+$check)}
        $nonce=$after[0].Name
        if($nonce -cnotmatch '^[a-f0-9]{24}$'){throw 'ZTF_TEST_NONCE'}
        $markerPath=Join-Path $after[0].FullName 'journal\arb-interrupted.json'
        $marker=Get-Content -LiteralPath $markerPath -Raw | ConvertFrom-Json
        if($marker.nonce -cne $nonce -or $marker.checkpoint -cne $check -or $marker.pid -ne $test.pid){throw 'ZTF_TEST_MARKER'}
        $name='DSGZtfR3Arb'+$nonce
        $state=Get-CimInstance Win32_Service -Filter ("Name='"+$name+"'")
        if(!$state -or $state.StartName -ine ('NT SERVICE\'+$name)){throw 'ZTF_TEST_SERVICE_MISSING'}
        $launch=$null
        if($check -eq 'StartBeforeReturn'){
            $witness=Join-Path $after[0].FullName 'arb-enroll-accepted.json'
            $request=Join-Path $after[0].FullName 'arb-enroll-request.json'
            $launch=Get-Content -LiteralPath $witness -Raw | ConvertFrom-Json
            if($launch.nonce -cne $nonce -or $launch.service -cne $name -or $launch.nativeStart -ne 0 -or
               $launch.requestSha256 -ine (Get-FileHash -LiteralPath $request).Hash -or
               (Test-Path -LiteralPath (Join-Path $after[0].FullName 'arb-enroll-return.json'))){throw 'ZTF_TEST_START_ACCEPTANCE'}
        }
        $recovered=RunChild ($child+[Environment]::NewLine+"& `$script -RecoverNonce '$nonce'") ($check+'-recover')
        if($recovered.code -ne 0){throw ('ZTF_TEST_RECOVERY_FAILED '+$check)}
        $recovery=$recovered.stdout | ConvertFrom-Json
        if($recovery.mode -ne 'recovery' -or $recovery.nonce -cne $nonce -or $recovery.serviceStarts -ne 0 -or
           'DISABLE_STOP_DELETE' -notin $recovery.actions -or @(Get-CimInstance Win32_Service -Filter ("Name LIKE 'DSGZtfR3%"+$nonce+"'")).Count){
            throw 'ZTF_TEST_RECOVERY_EVIDENCE'
        }
        $checks.Add([pscustomobject]@{checkpoint=$check;nonce=$nonce;controllerExit=$test.code;
            observedMode=$state.StartMode;observedState=$state.State;
            nativeStart=$(if($launch){$launch.nativeStart}else{$null});
            markerSha256=(Get-FileHash -LiteralPath $markerPath).Hash;
            actions=$recovery.actions;serviceStartsDuringRecovery=$recovery.serviceStarts;replicaPreserved=$recovery.replicaPreserved})
    }
    [ordered]@{host=$env:COMPUTERNAME;status='PASSED';checks=$checks.ToArray();pixInsightStarted=$false;admissionRequested=$false} |
        ConvertTo-Json -Depth 7 | Out-File -LiteralPath $Report -Encoding utf8 -NoClobber
    exit 0
}catch{
    [ordered]@{host=$env:COMPUTERNAME;status='INCOMPLETE';checks=$checks.ToArray();error=$_.Exception.Message} |
        ConvertTo-Json -Depth 7 | Out-File -LiteralPath $Report -Encoding utf8 -NoClobber
    exit 1
}
