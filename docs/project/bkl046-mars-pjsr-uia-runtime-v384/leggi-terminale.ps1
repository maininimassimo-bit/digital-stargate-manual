$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$null=[Reflection.Assembly]::Load('UIAutomationClient, Version=4.0.0.0, Culture=neutral, PublicKeyToken=31bf3856ad364e35')
$null=[Reflection.Assembly]::Load('UIAutomationTypes, Version=4.0.0.0, Culture=neutral, PublicKeyToken=31bf3856ad364e35')
$line=[Console]::In.ReadLine()
if(!$line -or $line.Length -gt 20000){throw 'PJSR_UIA_TICKET'}
$ticket=$line|ConvertFrom-Json
$interopBytes=[Convert]::FromBase64String($ticket.interop)
$sha=[Security.Cryptography.SHA256]::Create()
try { $interopPin=[BitConverter]::ToString($sha.ComputeHash($interopBytes)).Replace('-','').ToLowerInvariant() }
finally {$sha.Dispose()}
if($interopPin -cne 'd2fa2ebbed9e7138a23a3a19051ae783563e9a285e523ad9cfc12cd69eba503c'){throw 'PJSR_UIA_INTEROP_PIN'}
$interop=[Reflection.Assembly]::Load($interopBytes).GetType('DsgTerminalUia',$true)
$window=$ticket.window
$hwnd=[IntPtr]([Int64]$window.hwnd)
$proc=Get-Process -Id ([int]$window.pid) -ErrorAction Stop
$readerSession=(Get-Process -Id $PID).SessionId
function Assert-BoundWindow {
    $proc.Refresh()
    $owner=[uint32]0
    $class=[Text.StringBuilder]::new(256)
    $thread=$interop::GetWindowThreadProcessId($hwnd,[ref]$owner)
    if($proc.HasExited -or $readerSession -le 0 -or $readerSession -ne $window.session -or
       $proc.SessionId -ne $readerSession -or $thread -ne $window.threadId -or $owner -ne $window.pid -or
       $proc.StartTime.ToUniversalTime().ToFileTimeUtc().ToString() -cne $window.creationFiletime -or
       $proc.Path -ine $window.exe -or $interop::GetAncestor($hwnd,2) -ne $hwnd -or
       $interop::GetWindow($hwnd,4) -ne [IntPtr]::Zero -or
       !$interop::IsWindowVisible($hwnd) -or
       $interop::GetClassName($hwnd,$class,$class.Capacity) -le 0 -or
       $class.ToString() -cne $window.windowClass){throw 'PJSR_UIA_WINDOW_IDENTITY'}
}

function Select-Control($root,$selector) {
    if($selector.automationId -isnot [string] -or $selector.automationId.Length -lt 1 -or
       $selector.name -isnot [string] -or $selector.className -isnot [string] -or
       $selector.automationId.Length -gt 200 -or $selector.className.Length -gt 200 -or $selector.name.Length -gt 200){
        throw 'PJSR_UIA_SELECTOR_SCOPE'
    }
    $cond=[Windows.Automation.PropertyCondition]::new(
        [Windows.Automation.AutomationElement]::AutomationIdProperty,$selector.automationId)
    $found=$root.FindAll([Windows.Automation.TreeScope]::Descendants,$cond)
    if($found.Count -ne 1 -or $found[0].Current.ProcessId -ne $window.pid -or
       $found[0].Current.Name -cne $selector.name -or $found[0].Current.ClassName -cne $selector.className -or
       $found[0].Current.IsOffscreen){throw 'PJSR_UIA_SELECTOR_NOT_UNIQUE_OR_VISIBLE'}
    return $found[0]
}

Assert-BoundWindow
$root=[Windows.Automation.AutomationElement]::FromHandle($hwnd)
if($root.Current.ProcessId -ne $window.pid -or $root.Current.Name -cne $window.title){
    throw 'PJSR_UIA_ROOT'
}
$mainPattern=$null
if(!$root.TryGetCurrentPattern([Windows.Automation.WindowPattern]::Pattern,[ref]$mainPattern)){
    throw 'PJSR_UIA_WINDOW_PATTERN'
}
$console=Select-Control $root $ticket.profile.console
$command=Select-Control $root $ticket.profile.command
$empty=Select-Control $root $ticket.profile.emptyWorkspace
$consoleId=($console.GetRuntimeId() -join ',')
$commandId=($command.GetRuntimeId() -join ',')
$emptyId=($empty.GetRuntimeId() -join ',')
if(@($consoleId,$commandId,$emptyId|Select-Object -Unique).Count -ne 3){throw 'PJSR_UIA_SELECTORS_OVERLAP'}
$textPattern=$null
if(!$console.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern,[ref]$textPattern)){
    throw 'PJSR_UIA_CONSOLE_PATTERN'
}
$range=$textPattern.DocumentRange
if($range.GetAttributeValue([Windows.Automation.TextPattern]::IsReadOnlyAttribute) -isnot [bool] -or
   $range.GetAttributeValue([Windows.Automation.TextPattern]::IsReadOnlyAttribute) -ne $true){
    throw 'PJSR_UIA_CONSOLE_WRITABLE'
}
$transcript=$range.GetText(65537)
if(!$transcript -or $transcript.Length -gt 65536){throw 'PJSR_UIA_TRANSCRIPT_SIZE'}
$value=$null
if(!$command.TryGetCurrentPattern([Windows.Automation.ValuePattern]::Pattern,[ref]$value)){
    throw 'PJSR_UIA_COMMAND_PATTERN'
}
$documentCondition=[Windows.Automation.PropertyCondition]::new(
    [Windows.Automation.AutomationElement]::ControlTypeProperty,[Windows.Automation.ControlType]::Document)
$documents=$root.FindAll([Windows.Automation.TreeScope]::Descendants,$documentCondition)
$visibleDocuments=0
foreach($doc in $documents){
    if($doc.Current.ProcessId -ne $window.pid){throw 'PJSR_UIA_FOREIGN_DOCUMENT'}
    if(!$doc.Current.IsOffscreen -and ($doc.GetRuntimeId() -join ',') -cne $consoleId){$visibleDocuments++}
}
$windowsCondition=[Windows.Automation.PropertyCondition]::new(
    [Windows.Automation.AutomationElement]::ControlTypeProperty,[Windows.Automation.ControlType]::Window)
$modalCount=0
foreach($item in $root.FindAll([Windows.Automation.TreeScope]::Descendants,$windowsCondition)){
    if($item.Current.IsOffscreen){continue}
    $pattern=$null
    if($item.Current.ProcessId -ne $window.pid -or
       !$item.TryGetCurrentPattern([Windows.Automation.WindowPattern]::Pattern,[ref]$pattern)){
        throw 'PJSR_UIA_UNCLASSIFIED_WINDOW'
    }
    if($pattern.Current.IsModal){$modalCount++}
}
$other=$interop::OtherVisible([uint32]$window.pid,$hwnd)
$enabled=$interop::IsWindowEnabled($hwnd) -and $command.Current.IsEnabled -and
    !$value.Current.IsReadOnly -and $value.Current.Value -ceq '' -and !$mainPattern.Current.IsModal
Assert-BoundWindow
[ordered]@{pid=$window.pid;hwnd=$window.hwnd;session=$window.session;creationFiletime=$window.creationFiletime;
    windowClass=$window.windowClass;consoleDocumentId=$consoleId;windowInteractionState=$mainPattern.Current.WindowInteractionState.ToString();
    consoleIdle=[bool]$enabled;ownedModalWindows=$modalCount;otherVisibleWindows=$other;
    visibleDataDocuments=$visibleDocuments;transcript=$transcript} | ConvertTo-Json -Compress
