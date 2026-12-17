$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
$r='O:\BKL046-MARS-ZTF-V9-Nominale-Carico-20261208'
$installer='O:\BKL046-MARS-ZTF-V9-Installatore-Combinato-Replica-v7-20261208\Installa-Banco-Qt.ps1'
$worker=Join-Path $r 'carico.py'
$py='C:\Program Files\DSG-MARS-v12-Signer\python\python.exe'
if($env:COMPUTERNAME -ine 'DSG-SHARED' -or [Environment]::ProcessorCount -ne 4){throw 'BKL046_LOAD_HOST'}
if(@(Get-Service -Name 'DSGZtfR3*').Count -or @(Get-Process PixInsight -ErrorAction SilentlyContinue).Count){throw 'BKL046_LOAD_BUSY'}
if((Get-FileHash -LiteralPath $worker).Hash -ine 'c5d468b1131ae21cd257b11bbd3c37bcb23339ed282357b8d57801bd810b3ba4'){throw 'BKL046_LOAD_WORKER_PIN'}
if((Get-FileHash -LiteralPath $py).Hash -ine 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'){throw 'BKL046_LOAD_PYTHON_PIN'}
$raw=[IO.File]::ReadAllBytes($installer)
$sha=[Security.Cryptography.SHA256]::Create()
try{$pin=[BitConverter]::ToString($sha.ComputeHash($raw)).Replace('-','').ToLowerInvariant()}finally{$sha.Dispose()}
if($pin -cne '2295fe95d5b26744937f942974dca4764621d5c9d5609691337a5aae7c5cd34a'){throw 'BKL046_LOAD_INSTALLER_PIN'}
$parent='C:\Program Files'
if((Get-Item -LiteralPath $parent).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'BKL046_LOAD_PARENT'}
$runRoot=Join-Path $parent ('DSG-BKL046-Load-'+[guid]::NewGuid().ToString('N'))
if(Test-Path -LiteralPath $runRoot){throw 'BKL046_LOAD_PATH_COLLISION'}
$security=[Security.AccessControl.DirectorySecurity]::new()
$security.SetSecurityDescriptorSddlForm('O:BAD:P(A;OICI;FA;;;BA)(A;OICI;FA;;;SY)(A;OICI;0x1200a9;;;AU)')
$null=[IO.Directory]::CreateDirectory($runRoot,$security)
$fsutil='C:\Windows\System32\fsutil.exe'
function Read-LabIdentity{
    if((Get-Item -LiteralPath $runRoot -Force).Attributes -band [IO.FileAttributes]::ReparsePoint){throw 'BKL046_LOAD_ROOT'}
    $acl=Get-Acl -LiteralPath $runRoot
    $sids=[Security.Principal.SecurityIdentifier]
    $rules=@($acl.GetAccessRules($true,$true,$sids))
    $allowed=@{'S-1-5-32-544'=0x1f01ff;'S-1-5-18'=0x1f01ff;'S-1-5-11'=0x1200a9}
    if(!$acl.AreAccessRulesProtected -or $acl.GetOwner($sids).Value -cne 'S-1-5-32-544' -or
       $rules.Count -ne $allowed.Count){throw 'BKL046_LOAD_DACL'}
    foreach($rule in $rules){
        $sid=$rule.IdentityReference.Value
        if(!$allowed.ContainsKey($sid) -or $rule.IsInherited -or $rule.AccessControlType -ne 'Allow' -or
            [int]$rule.FileSystemRights -ne $allowed[$sid] -or [int]$rule.InheritanceFlags -ne 3 -or
            [int]$rule.PropagationFlags -ne 0){throw 'BKL046_LOAD_DACL'}
        $allowed.Remove($sid)
    }
    $id=& $fsutil file queryfileid $runRoot
    if($LASTEXITCODE -ne 0 -or ($id -join '') -notmatch '0x[0-9a-fA-F]+'){throw 'BKL046_LOAD_FILE_ID'}
    $Matches[0]
}
$labId=Read-LabIdentity
$started=@()
$forced=@()
$cleanupErrors=@()
$benchError=$null
$readyMs=$null
$terminalMs=$null
$terminalSha=$null
$report=$null
try{
    foreach($index in 1,2){
        $bootstrap="import hashlib,sys; from pathlib import Path; b=Path(sys.argv[1]).read_bytes(); assert hashlib.sha256(b).hexdigest()=='c5d468b1131ae21cd257b11bbd3c37bcb23339ed282357b8d57801bd810b3ba4'; del sys.argv[1]; exec(compile(b,'pinned-load-worker','exec'))"
        $args='-I -S -B -c "{0}" "{1}" "{2}" {3}' -f $bootstrap,$worker,$runRoot,$index
        $proc=Start-Process -FilePath $py -ArgumentList $args -PassThru -WindowStyle Hidden
        $started+= $proc
        $proc.PriorityClass=[Diagnostics.ProcessPriorityClass]::BelowNormal
    }
    $deadline=[DateTime]::UtcNow.AddSeconds(10)
    do{
        if(@($started | Where-Object HasExited).Count){throw 'BKL046_LOAD_EARLY_EXIT'}
        $ready=[IO.File]::Exists("$runRoot\worker-1.jsonl") -and [IO.File]::Exists("$runRoot\worker-2.jsonl")
        if(!$ready){Start-Sleep -Milliseconds 100}
    }while(!$ready -and [DateTime]::UtcNow -lt $deadline)
    if(!$ready){throw 'BKL046_LOAD_NOT_READY'}
    try{
        & ([ScriptBlock]::Create([Text.Encoding]::UTF8.GetString($raw))) |
            Out-File -LiteralPath "$runRoot\replica.txt" -Encoding UTF8 -NoClobber
    }catch{
        $benchError=$_.Exception.Message
    }
    $reportPath=Join-Path $runRoot 'replica.txt'
    if(Test-Path -LiteralPath $reportPath){
        $report=Get-Content -LiteralPath $reportPath -Raw|ConvertFrom-Json
        if($report.nonce -cnotmatch '^[a-f0-9]{24}$'){throw 'BKL046_LOAD_BAD_NONCE'}
        $service=Join-Path ('O:\BKL046-R3-QtReplica-'+$report.nonce) 'service-out'
        $readyPath=Join-Path $service 'ready.json'
        $term=Join-Path $service 'terminal.json'
        if([IO.File]::Exists($readyPath)){
            $readyMs=([DateTimeOffset]([IO.File]::GetLastWriteTimeUtc($readyPath))).ToUnixTimeMilliseconds()
        }
        if([IO.File]::Exists($term)){
            $terminalMs=([DateTimeOffset]([IO.File]::GetLastWriteTimeUtc($term))).ToUnixTimeMilliseconds()
            $terminalSha=(Get-FileHash -LiteralPath $term).Hash
        }
    }
}finally{
    try{
        [IO.File]::WriteAllText("$runRoot\stop",'stop')
    }catch{
        $cleanupErrors+=$_.Exception.GetType().Name
    }finally{
        foreach($proc in $started){
            try{
                if(!$proc.WaitForExit(5000)){
                    $forced+=$proc.Id
                    $proc.Kill()
                    if(!$proc.WaitForExit(5000)){throw 'BKL046_LOAD_STOP_TIMEOUT'}
                }
            }catch{
                $cleanupErrors+=$_.Exception.GetType().Name
            }finally{
                $proc.Dispose()
            }
        }
    }
    if((Read-LabIdentity) -cne $labId){throw 'BKL046_LOAD_ROOT_DRIFT'}
    [ordered]@{host=$env:COMPUTERNAME;run=$runRoot;scenario='two CPU workers below normal';logicalProcessors=4;
        replicaNonce=$report.nonce;status=$report.status;readyMs=$readyMs;terminalMs=$terminalMs;terminalSha256=$terminalSha;
        error=$benchError;workerCount=$started.Count;forcedStops=$forced;cleanupErrors=$cleanupErrors;
        directoryIdentity=$labId;daclProtectedVerified=$true;
        servicesRemaining=@(Get-Service -Name 'DSGZtfR3*').Count;
        pixInsightRunning=@(Get-Process PixInsight -ErrorAction SilentlyContinue).Count} |
        ConvertTo-Json -Depth 7 | Out-File -LiteralPath "$runRoot\run.json" -Encoding UTF8 -NoClobber
}
Get-Content -LiteralPath "$runRoot\run.json"