Set-StrictMode -Version 2

function Add-QtProtectedInputs([string]$Destination){
    $manifestPath=Join-Path $stageRoot 'manifest.json'
    $raw=[IO.File]::ReadAllBytes($manifestPath)
    if((Get-ZtfQtDigest $raw) -cne $stagePin){throw 'ZTF_QT_INSTALL_STAGE_PIN'}
    $manifest=[Text.Encoding]::UTF8.GetString($raw)|ConvertFrom-Json
    if($manifest.schema -cne 'BKL046_ZTF_R3_COMBINED_REPLICA_STAGE_V1' -or @($manifest.files).Count -ne 100){
        throw 'ZTF_QT_INSTALL_STAGE_MANIFEST'
    }
    foreach($row in $manifest.files){
        if($row.file -cnotmatch '^[A-Za-z0-9][A-Za-z0-9_.-]{0,80}$'){throw 'ZTF_QT_INSTALL_STAGE_MEMBER'}
        $sourceFile=Join-Path $stageRoot $row.file
        $data=[IO.File]::ReadAllBytes($sourceFile)
        if($data.Length -ne $row.bytes -or (Get-ZtfQtDigest $data) -cne $row.sha256){
            throw 'ZTF_QT_INSTALL_STAGE_DIGEST'
        }
        if($Destination){
            $target=Join-Path $Destination $row.file
            if(Test-Path -LiteralPath $target){
                if((Get-FileHash -LiteralPath $target).Hash -ine $row.sha256){throw 'ZTF_QT_INSTALL_STAGE_COLLISION'}
            }else{NewFile $target $data}
        }
    }
}

function Invoke-QtPython([string[]]$Arguments,[string]$Stdout,[string]$Stderr){
    $info=[Diagnostics.ProcessStartInfo]::new()
    $info.FileName=$py
    $info.Arguments=($Arguments | ForEach-Object {
        if($_.Contains('"') -or $_.EndsWith('\')){throw 'ZTF_QT_INSTALL_PYTHON_ARGUMENT'}
        '"'+$_+'"'
    }) -join ' '
    $info.UseShellExecute=$false
    $info.CreateNoWindow=$true
    $info.RedirectStandardOutput=$true
    $info.RedirectStandardError=$true
    $info.EnvironmentVariables.Clear()
    foreach($name in 'SystemRoot','WINDIR','COMPUTERNAME','TEMP','TMP'){
        $value=[Environment]::GetEnvironmentVariable($name)
        if($value){$info.EnvironmentVariables[$name]=$value}
    }
    $process=[Diagnostics.Process]::Start($info)
    [pscustomobject]@{process=$process;output=$process.StandardOutput.ReadToEndAsync();
        errors=$process.StandardError.ReadToEndAsync();stdoutPath=$Stdout;stderrPath=$Stderr}
}

function Complete-QtPython($Run,[int]$TimeoutMs){
    if(!$Run.process.WaitForExit($TimeoutMs)){throw ("ZTF_QT_INSTALL_CHILD_STILL_RUNNING "+$Run.process.Id)}
    $out=$Run.output.GetAwaiter().GetResult()
    $errors=$Run.errors.GetAwaiter().GetResult()
    NewFile $Run.stdoutPath ([Text.Encoding]::UTF8.GetBytes([string]$out))
    NewFile $Run.stderrPath ([Text.Encoding]::UTF8.GetBytes([string]$errors))
    if($Run.process.ExitCode -ne 0 -or $errors){throw 'ZTF_QT_INSTALL_PYTHON_RESULT'}
    $out
}

function Invoke-CombinedQt($ReceiptAudit){
    $qtRoot='O:\BKL046-R3-QtReplica-'+$nonce
    $operator=$sids.operator
    $serviceName=$roleNames.operator
    $read="(A;OICI;0x1200a9;;;$operator)"
    $write="(A;OICI;0x1301bf;;;$operator)"
    $previous=$installed[$serviceName]
    $qtDirs=[ordered]@{}
    $startAt=$directories.Count
    DirectoryAcl $qtRoot $read
    foreach($name in 'pending','state',('BKL046-R3-QtClaim-'+$nonce)){
        DirectoryAcl (Join-Path $qtRoot $name) $read
    }
    DirectoryAcl (Join-Path $qtRoot 'service-out') $write
    DirectoryAcl (Join-Path $qtRoot 'control-out') ''
    DirectoryAcl (Join-Path $qtRoot 'observer-vault') ''
    for($i=$startAt;$i -lt $directories.Count;$i++){
        $known=$directories[$i]
        $qtDirs[$known.path]=$known
    }
    # Keep the O: replica as evidence. Ordinary v5 cleanup covers only its C: bundle.
    $directories.RemoveRange($startAt,$directories.Count-$startAt)
    $lot=Join-Path $journalRoot 'qt-receipts.json'
    NewFile $lot ([Text.Encoding]::UTF8.GetBytes((@{batch=$batch;authorityReadback=$ReceiptAudit}|ConvertTo-Json -Depth 9 -Compress)))
    $copy=@{
        'controller_fixture.py'='controller-fixture.py'
        'osservatore_fixture_scm.py'='osservatore-fixture-scm.py'
    }
    foreach($name in $copy.Keys){
        NewFile (Join-Path $root $name) ([IO.File]::ReadAllBytes((Join-Path $root $copy[$name])))
    }
    $plan=Join-Path $qtRoot 'controller.json'
    $prepared=Invoke-QtPython @('-I','-S','-B',(Join-Path $root 'prepara-piano-qt.py'),$nonce,$root,$lot,$plan) (Join-Path $journalRoot 'qt-plan.stdout') (Join-Path $journalRoot 'qt-plan.stderr')
    $pins=(Complete-QtPython $prepared 45000)|ConvertFrom-Json
    $fixture=Join-Path $qtRoot 'fixture.json'
    $made=Invoke-QtPython @('-I','-S','-B',(Join-Path $root 'collauda.py'),$node,$fixture) (Join-Path $journalRoot 'qt-fixture.stdout') (Join-Path $journalRoot 'qt-fixture.stderr')
    $null=Complete-QtPython $made 60000
    $run=Invoke-QtPython @('-I','-S','-B',(Join-Path $root 'collauda-combinata.py'),$nonce,$qtRoot) (Join-Path $journalRoot 'qt-run.stdout') (Join-Path $journalRoot 'qt-run.stderr')
    $pending=Join-Path $qtRoot 'pending'
    $requestPath=Join-Path $pending 'request.json'
    $dispatchPath=Join-Path $pending 'dispatch.json'
    $deadline=[DateTime]::UtcNow.AddSeconds(150)
    $image=$null
    try{
        while(!(Test-Path -LiteralPath $dispatchPath)){
            if($run.process.HasExited){
                $null=Complete-QtPython $run 5000
                throw 'ZTF_QT_INSTALL_EARLY_EXIT'
            }
            if([DateTime]::UtcNow -gt $deadline){throw 'ZTF_QT_INSTALL_NO_DISPATCH'}
            Start-Sleep -Milliseconds 150
        }
        $dispatch=Get-Content -LiteralPath $dispatchPath -Raw | ConvertFrom-Json
        if($dispatch.nonce -cne $nonce -or $dispatch.requestSha256 -cnotmatch '^[a-f0-9]{64}$'){
            throw 'ZTF_QT_INSTALL_DISPATCH_VALUE'
        }
        $preflight={
            foreach($known in $qtDirs.Values){
                $actual=Get-ZtfReplicaObject $known.path $true
                if($actual.identity -cne $known.identity -or $actual.security -cne $known.security){return $false}
            }
            $size=(Get-Item -LiteralPath $requestPath).Length
            $req=Get-ZtfReplicaObject $requestPath $false
            return ($size -gt 0 -and $size -le 65536 -and $req.identity -and
                    (Get-FileHash -LiteralPath $requestPath).Hash -ieq $dispatch.requestSha256 -and
                    (Get-FileHash -LiteralPath $plan).Hash -ieq $pins.planSha256)
        }
        $image=New-ZtfQtImage $nonce $dispatch.requestSha256 $pins.pending $pins.serviceOut
        try{
            $result=Start-ZtfQtReplica $nonce $dispatch.requestSha256 $pins.pending $pins.serviceOut $previous $journalRoot $preflight
        }finally{
            $current=State $serviceName
            if($current -and $current.PathName -ceq $image){$installed[$serviceName]=$image}
        }
        $ack=Join-Path $qtRoot 'control-out\dispatch-return.json'
        $ackBytes=[Text.Encoding]::UTF8.GetBytes(($result|ConvertTo-Json -Depth 8 -Compress))
        $ackTemp=Join-Path $qtRoot ('control-out\.'+[guid]::NewGuid().ToString('N')+'.partial')
        $handle=[IO.File]::Open($ackTemp,'CreateNew','Write','None')
        try{$handle.Write($ackBytes,0,$ackBytes.Length);$handle.Flush($true)}finally{$handle.Dispose()}
        [IO.File]::Move($ackTemp,$ack)
        $evidence=(Complete-QtPython $run 180000)|ConvertFrom-Json
        if(!$evidence.retainedFixtureRelease -or $evidence.terminal.result.session -ne 0 -or
           !$evidence.terminal.result.restricted -or $evidence.terminal.result.vaultReads -ne 3 -or
           $evidence.nativeAdmission -or $evidence.pixInsightStarted){throw 'ZTF_QT_INSTALL_EVIDENCE'}
        return $evidence
    }finally{
        if(!$run.process.HasExited){$null=$run.process.WaitForExit(30000)}
        if(!$run.process.HasExited){throw ("ZTF_QT_INSTALL_CHILD_STILL_RUNNING "+$run.process.Id)}
        $run.process.Dispose()
    }
}
