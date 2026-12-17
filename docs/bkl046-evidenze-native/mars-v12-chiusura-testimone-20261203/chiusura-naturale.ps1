function Invoke-VerifiedNaturalClose {
    [CmdletBinding()]
    param(
        [Parameter(Mandatory)][Diagnostics.Process]$Original,
        [Parameter(Mandatory)][string]$ExpectedBirth,
        [Parameter(Mandatory)][long]$ExpectedHwnd,
        [Parameter(Mandatory)][string]$AttemptFile,
        [Parameter(Mandatory)][scriptblock]$Guard
    )
    $ErrorActionPreference='Stop'
    if($ExpectedHwnd -le 0){throw 'INVALID_EXPECTED_WINDOW'}
    function Assert-CurrentIdentity {
        $Original.Refresh()
        if($Original.HasExited -or
           $Original.StartTime.ToUniversalTime().ToFileTimeUtc().ToString() -cne $ExpectedBirth -or
           $Original.MainWindowHandle.ToInt64() -ne $ExpectedHwnd){throw 'ORIGINAL_WINDOW_IDENTITY_CHANGED'}
    }
    if(Test-Path -LiteralPath $AttemptFile){throw 'CLOSE_ALREADY_ATTEMPTED'}
    Assert-CurrentIdentity
    $identity=[ordered]@{pid=$Original.Id;creationFiletime=$ExpectedBirth;window=$ExpectedHwnd}
    $held=$Original.SafeHandle
    if($held.IsClosed -or $held.IsInvalid){throw 'ORIGINAL_HANDLE_UNAVAILABLE'}
    if((& $Guard) -ne $true){throw 'CLOSE_GUARD_REFUSED'}
    Assert-CurrentIdentity
    $buffer=[Text.Encoding]::UTF8.GetBytes(($identity | ConvertTo-Json -Compress)+[Environment]::NewLine)
    $stream=[IO.File]::Open($AttemptFile,'CreateNew','Write','None')
    try{
        $stream.Write($buffer,0,$buffer.Length)
        $stream.Flush($true)
    }finally{$stream.Dispose()}
    if((& $Guard) -ne $true){throw 'CLOSE_GUARD_AFTER_ATTEMPT'}
    Assert-CurrentIdentity
    if(![object]::ReferenceEquals($Original.SafeHandle,$held) -or $held.IsClosed -or $held.IsInvalid){
        throw 'ORIGINAL_HANDLE_CHANGED'
    }
    if(!$Original.CloseMainWindow()){throw 'CLOSE_REQUEST_NOT_ACCEPTED'}
    if(!$Original.WaitForExit(8000)){throw 'ORIGINAL_EXIT_UNCONFIRMED'}
    if(![object]::ReferenceEquals($Original.SafeHandle,$held) -or !$Original.HasExited){
        throw 'ORIGINAL_HANDLE_EXIT_UNCONFIRMED'
    }
    $code=$Original.ExitCode
    if($code -ne 0){throw ('ORIGINAL_EXIT_NONZERO_'+$code)}
    [ordered]@{pid=$identity.pid;creationFiletime=$identity.creationFiletime;window=$identity.window
        exitCode=$code;sameProcessHandle=$true;closeRequests=1;reservationReleased=$false}
}
