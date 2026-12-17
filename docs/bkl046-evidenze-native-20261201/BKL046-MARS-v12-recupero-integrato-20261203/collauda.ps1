$ErrorActionPreference='Stop'
$PSNativeCommandUseErrorActionPreference=$false
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or (Get-Process -Id $PID).SessionId -le 0) {throw 'Sessione valida richiesta'}
$root=$PSScriptRoot
$replica='O:\BKL046-MARS-v12-riconciliazione-replica-20261203\verifica.py'
$helper='C:\Users\DSGSetup\Documents\Codex\2026-11-19\usa-computer-use-per-aprire-esplora\work\rehearse-bkl046-disposition-pinned.py'
$archive='U:\coordinatore-r4-bkl046\BKL046-MARS-v12-riscontro-prova-20261203'
$close='O:\BKL046-MARS-v12-chiusura-testimone-20261203\chiusura-naturale.ps1'
$python='C:\Program Files\WindowsApps\OpenAI.CodexPrimaryRuntime.v26-1130-87-0_26.1130.87.0_x64__3k8sg7r9htsxt\dependencies\python\python.exe'
$gate='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state\active.json'
if((Get-FileHash $close).Hash -ine 'bf3bfbca11dd3678e87c86970e0b08fde9f9c5225b47d7056ed99c7a8605d9fa' -or
   (Get-FileHash $python).Hash -ine 'c42d93504af87179011bdf7cbd81a1fd1e834ce8df36e49e34f12148e32c368d'){
   throw 'Binari o primitiva difformi'
}
. $close
$gateBefore=(Get-FileHash -LiteralPath $gate).Hash
$identityBefore=(@(Get-Process PixInsight -ErrorAction SilentlyContinue | Select Id,SessionId,@{n='Hwnd';e={$_.MainWindowHandle.ToInt64()}},@{n='Created';e={$_.StartTime.ToFileTimeUtc()}}) | Sort Id | ConvertTo-Json -Compress)
$work=Join-Path ([IO.Path]::GetTempPath()) ('dsg-mars-v12-recovery-lab-'+[guid]::NewGuid().ToString('N'))
$null=New-Item -ItemType Directory -Path $work
$work=(Get-Item -LiteralPath $work).FullName
$witness=Join-Path $work 'testimone.py'
$code=@'
import ctypes,sys
sys.path.insert(0,"C:/Program Files/DSG-MARS-UI-v12/qt-runtime")
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication,QLabel
app=QApplication([])
view=QLabel("MARS recovery integration witness")
view.setWindowTitle(sys.argv[1])
view.resize(360,150)
view.show()
user=ctypes.WinDLL("user32")
user.ShowWindow.argtypes=[ctypes.c_void_p,ctypes.c_int]
QTimer.singleShot(100,lambda:user.ShowWindow(int(view.winId()),4))
QTimer.singleShot(30000,lambda:app.exit(99))
raise SystemExit(app.exec())
'@
[IO.File]::WriteAllText($witness,$code)
$caption='DSG-v12-recovery-integration-'+[guid]::NewGuid().ToString('N')
$proc=Start-Process -FilePath $python -WindowStyle Hidden -ArgumentList @('-I','-S','-B',('"'+$witness+'"'),$caption) -PassThru
$bridge=Join-Path $root 'lega-replica.py'
function Lega([string]$mode,[string[]]$params) {
    $out=& $python -I -S -B $bridge $work $mode $replica $helper $archive @params 2>&1
    [pscustomobject]@{code=$LASTEXITCODE;output=($out -join [Environment]::NewLine)}
}
function Nuova-Ricevuta($name,$data) {
    $leaf=Join-Path $work $name
    $raw=[Text.Encoding]::UTF8.GetBytes(($data|ConvertTo-Json -Compress))
    $stream=[IO.File]::Open($leaf,'CreateNew','Write','None')
    try {$stream.Write($raw,0,$raw.Length); $stream.Flush($true)} finally {$stream.Dispose()}
    [pscustomobject]@{path=$leaf;sha=(Get-FileHash -LiteralPath $leaf).Hash.ToLowerInvariant()}
}
try {
    $timer=[Diagnostics.Stopwatch]::StartNew()
    do{
        Start-Sleep -Milliseconds 100
        $proc.Refresh()
        if($proc.HasExited -or $timer.ElapsedMilliseconds -gt 8000){throw 'Finestra testimone assente'}
    }while($proc.MainWindowHandle.ToInt64() -le 0 -or $proc.MainWindowTitle -cne $caption)
    $birth=$proc.StartTime.ToUniversalTime().ToFileTimeUtc().ToString()
    $hwnd=$proc.MainWindowHandle.ToInt64()
    $scope=Lega 'prepare' @([string]$proc.Id,$birth,[string]$hwnd)
    if($scope.code -ne 0){throw $scope.output}
    $guard={
        $check=Lega 'guard' @($scope.output)
        $check.code -eq 0 -and $check.output -ceq 'GUARD_OK'
    }
    $closed=Invoke-VerifiedNaturalClose -Original $proc -ExpectedBirth $birth -ExpectedHwnd $hwnd -AttemptFile (Join-Path $work 'attempt.json') -Guard $guard
    $good=Nuova-Ricevuta 'actual-qt-close.json' $closed
    $badObject=[ordered]@{}+ $closed
    $badObject['pid']=[int]$closed.pid+1
    $different=Nuova-Ricevuta 'wrong-process.json' $badObject
    $cases=@(
        @{name='ricevuta con hash diverso';args=@($scope.output,$good.path,('0'*64));expected='CLOSE_EVIDENCE_DIGEST'},
        @{name='ricevuta con PID diverso';args=@($scope.output,$different.path,$different.sha);expected='CLOSE_EVIDENCE_IDENTITY_OR_EXIT'}
    )
    $rejects=@(foreach($row in $cases){
        $reject=Lega 'apply' $row.args
        if($reject.code -ne 1 -or !$reject.output.Contains($row.expected) -or
           !(Test-Path -LiteralPath (Join-Path $work 'active.json'))){throw "Controllo negativo difforme: $($row.name)"}
        $row.name
    })
    $first=Lega 'apply' @($scope.output,$good.path,$good.sha)
    $second=Lega 'apply' @($scope.output,$good.path,$good.sha)
    if($first.code -ne 0 -or $second.code -ne 0 -or $first.output -cne $second.output){throw "Transizione difforme $($first.output) $($second.output)"}
    $decision=$first.output|ConvertFrom-Json
    if(!$decision.activeArchived -or !$decision.originalRecordsPreserved -or $decision.ordinaryReleaseCreated){throw 'Ricevuta finale di prova difforme'}
    $identityAfter=(@(Get-Process PixInsight -ErrorAction SilentlyContinue | Select Id,SessionId,@{n='Hwnd';e={$_.MainWindowHandle.ToInt64()}},@{n='Created';e={$_.StartTime.ToFileTimeUtc()}}) | Sort Id | ConvertTo-Json -Compress)
    if($gateBefore -cne (Get-FileHash -LiteralPath $gate).Hash -or $identityBefore -cne $identityAfter){throw 'Registro o PixInsight reale cambiato'}
    $summary=[ordered]@{schema='BKL046_MARS_V12_INTEGRATED_RECOVERY_FIXTURE_V1';scope='LAB_ONLY';
        physicalWitnessExit=$closed;negativeControls=$rejects;disposition=$decision;replayIdempotent=$true;
        canonicalR4BeforeAfterSha256=$gateBefore;pixInsightProcessIdentityPreserved=$true;canonicalRegistryWritten=$false;
        admissionRequested=$false}
    [IO.File]::WriteAllText((Join-Path $root 'riscontro.json'),($summary|ConvertTo-Json -Depth 10))
    $summary | ConvertTo-Json -Depth 10
} finally {
    if(!$proc.HasExited -and $proc.MainWindowTitle -ceq $caption){
        $null=$proc.CloseMainWindow()
        $null=$proc.WaitForExit(3000)
    }
    $proc.Dispose()
}
