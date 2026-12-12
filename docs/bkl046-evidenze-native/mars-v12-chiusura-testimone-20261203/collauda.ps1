param([Parameter(Mandatory)][string]$Report)

$ErrorActionPreference='Stop'
. (Join-Path $PSScriptRoot 'chiusura-naturale.ps1')
$lab=Join-Path ([IO.Path]::GetTempPath()) ('DSG-OrdinaryClose-'+[guid]::NewGuid().ToString('N'))
$null=New-Item -ItemType Directory -Path $lab
$currentRuntime = Split-Path (Split-Path (Split-Path (Get-Command node.exe).Source))
$python=Join-Path $currentRuntime 'python\python.exe'
$pyCode = @"
import ctypes,sys
sys.path.insert(0,"C:/Program Files/DSG-MARS-UI-v12/qt-runtime")
from PySide6.QtCore import QTimer
from PySide6.QtWidgets import QApplication,QLabel
app=QApplication([])
view=QLabel("MARS recovery witness")
view.setWindowTitle(sys.argv[1])
view.resize(360,150)
view.show()
user=ctypes.WinDLL("user32")
user.ShowWindow.argtypes=[ctypes.c_void_p,ctypes.c_int]
QTimer.singleShot(100,lambda:user.ShowWindow(int(view.winId()),4))
QTimer.singleShot(18000,lambda:app.exit(99))
code=app.exec()
sys.exit(code or int(sys.argv[2]))
"@
$pyFile=Join-Path $lab 'testimone.py'
[IO.File]::WriteAllText($pyFile,$pyCode,[Text.UTF8Encoding]::new($false))

function Start-TestWindow([int]$ExitCode) {
    $caption='DSG-recovery-witness-'+[guid]::NewGuid().ToString('N')
    $proc=Start-Process -FilePath $python -WindowStyle Hidden -ArgumentList @('-I','-S','-B',('"' + $pyFile + '"'),$caption,[string]$ExitCode) -PassThru
    $deadline=[Diagnostics.Stopwatch]::StartNew()
    do{
        Start-Sleep -Milliseconds 100
        $proc.Refresh()
        if($proc.HasExited -or $deadline.ElapsedMilliseconds -gt 8000){throw 'FIXTURE_WINDOW_MISSING'}
    }while($proc.MainWindowHandle.ToInt64() -le 0 -or $proc.MainWindowTitle -cne $caption)
    [pscustomobject]@{Process=$proc;Birth=$proc.StartTime.ToUniversalTime().ToFileTimeUtc().ToString();Hwnd=$proc.MainWindowHandle.ToInt64()}
}

function Assert-Refused([scriptblock]$Action,[string]$Reason) {
    try{& $Action | Out-Null}
    catch {
        if($_.Exception.Message -cne $Reason){throw}
        return
    }
    throw "Accepted unexpected action $Reason"
}

$fixture=Start-TestWindow 0
$nonzero=$null
try{
    $p=$fixture.Process
    $intent=Join-Path $lab 'ordinary.json'
    Assert-Refused {Invoke-VerifiedNaturalClose -Original $p -ExpectedBirth '1' -ExpectedHwnd $fixture.Hwnd -AttemptFile $intent -Guard {$true}} 'ORIGINAL_WINDOW_IDENTITY_CHANGED'
    Assert-Refused {Invoke-VerifiedNaturalClose -Original $p -ExpectedBirth $fixture.Birth -ExpectedHwnd $fixture.Hwnd -AttemptFile $intent -Guard {$false}} 'CLOSE_GUARD_REFUSED'
    if((Test-Path -LiteralPath $intent) -or $p.HasExited){throw 'REJECTION_HAD_SIDE_EFFECT'}
    $success=Invoke-VerifiedNaturalClose -Original $p -ExpectedBirth $fixture.Birth -ExpectedHwnd $fixture.Hwnd -AttemptFile $intent -Guard {$true}
    Assert-Refused {Invoke-VerifiedNaturalClose -Original $p -ExpectedBirth $fixture.Birth -ExpectedHwnd $fixture.Hwnd -AttemptFile $intent -Guard {$true}} 'CLOSE_ALREADY_ATTEMPTED'
    $nonzero=Start-TestWindow 37
    Assert-Refused {Invoke-VerifiedNaturalClose -Original $nonzero.Process -ExpectedBirth $nonzero.Birth -ExpectedHwnd $nonzero.Hwnd -AttemptFile (Join-Path $lab 'nonzero.json') -Guard {$true}} 'ORIGINAL_EXIT_NONZERO_37'
    $result=[ordered]@{
        schema='BKL046_MARS_RECOVERY_ORDINARY_CLOSE_FIXTURE_V1'
        host=$env:COMPUTERNAME
        successfulFixture=$success
        rejected=@('wrong birth','failed guard','duplicate request','nonzero exit')
        nonzeroFixturePid=$nonzero.Process.Id
        nonzeroFixtureExit=$nonzero.Process.ExitCode
        canonicalRegistryWritten=$false
        pixInsightInputSent=$false
    }
    [IO.File]::WriteAllText($Report,($result|ConvertTo-Json -Depth 7)+[Environment]::NewLine,[Text.UTF8Encoding]::new($false))
    $result | ConvertTo-Json -Depth 7
}finally{
    foreach($owned in $fixture,$nonzero){
        if($owned -and !$owned.Process.HasExited){
            $null=$owned.Process.CloseMainWindow()
            $null=$owned.Process.WaitForExit(5000)
        }
    }
}
