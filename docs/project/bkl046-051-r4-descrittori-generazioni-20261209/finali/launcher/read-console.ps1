$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class F06ConsoleWindow {
    [DllImport("user32.dll")] public static extern uint GetWindowThreadProcessId(IntPtr hwnd, out uint pid);
    [DllImport("user32.dll")] public static extern IntPtr GetAncestor(IntPtr hwnd, uint flag);
    [DllImport("user32.dll",CharSet=CharSet.Unicode)] public static extern int GetWindowText(IntPtr hwnd, System.Text.StringBuilder text, int length);
    [DllImport("user32.dll")] public static extern bool IsWindowEnabled(IntPtr hwnd);
    [DllImport("user32.dll")] public static extern bool IsWindowVisible(IntPtr hwnd);
}
"@

$registry = 'K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$image = 'C:\Program Files\PixInsight\bin\PixInsight.exe'
$imageHash = '76d2339130b58be3d112b66cafc578d9f859d80c96842b2ba2dfbbdcdc8b2943'
$title = 'PixInsight'
$consoleId = 'pi::PixInsightApplication.MWContainer.MWContainer.AHWContainer.AHWContents.CWContainer.CWConsole'
$consoleClass = 'CWConsole'
$selectorProperty = [Windows.Automation.AutomationElement]::AutomationIdProperty
$selectorAlternative = [Windows.Automation.AutomationElement]::ClassNameProperty

$binding = [Console]::In.ReadToEnd() | ConvertFrom-Json
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or
    $binding.operation -cne '05664aa9514d4debb235d72284e00693' -or
    $binding.reservation -cnotmatch '^[a-f0-9]{8}(?:-[a-f0-9]{4}){3}-[a-f0-9]{12}$' -or
    $binding.request -cnotmatch '^[a-f0-9]{64}$' -or $binding.acquiredSha256 -cnotmatch '^[a-f0-9]{64}$' -or
    $binding.originalSha256 -cnotmatch '^[a-f0-9]{64}$') {
    throw 'F06_CONSOLE_SCOPE'
}
$process = Get-Process -Id $binding.pid
$handle = $process.Handle
$session = (Get-Process -Id $PID).SessionId
$hwnd = [IntPtr]([Int64]$binding.hwnd)

function Assert-ConsoleBinding {
    $process.Refresh()
    $owner = [uint32]0
    $label = [Text.StringBuilder]::new(200)
    $null = [F06ConsoleWindow]::GetWindowText($hwnd,$label,$label.Capacity)
    if ($process.HasExited -or $session -le 0 -or $process.SessionId -ne $session -or
        $process.SessionId -ne $binding.session -or
        $process.StartTime.ToUniversalTime().ToFileTimeUtc().ToString() -cne $binding.creationFiletime -or
        [F06ConsoleWindow]::GetWindowThreadProcessId($hwnd,[ref]$owner) -eq 0 -or $owner -ne $process.Id -or
        [F06ConsoleWindow]::GetAncestor($hwnd,2) -ne $hwnd -or
        ![F06ConsoleWindow]::IsWindowVisible($hwnd) -or ![F06ConsoleWindow]::IsWindowEnabled($hwnd) -or
        $label.ToString() -cne $title) { throw 'F06_CONSOLE_WINDOW' }

    $reservation = $binding.reservation
    $pins = [ordered]@{
        'active.json' = $binding.acquiredSha256
        "$reservation-acquired.json" = $binding.acquiredSha256
        "$reservation-original.json" = $binding.originalSha256
    }
    $records = @{}
    foreach ($name in $pins.Keys) {
        $raw = [IO.File]::ReadAllBytes((Join-Path $registry $name))
        $sha = [Security.Cryptography.SHA256]::Create()
        try { $actual = [BitConverter]::ToString($sha.ComputeHash($raw)).Replace('-','').ToLowerInvariant() }
        finally { $sha.Dispose() }
        if ($raw.Length -gt 8192 -or $actual -cne $pins[$name]) {throw 'F06_CONSOLE_DECLARED_RECORD'}
        $records[$name] = [Text.Encoding]::UTF8.GetString($raw) | ConvertFrom-Json
    }
    $active = $records['active.json']
    $original = $records["$reservation-original.json"]
    if ($active.reservation -cne $reservation -or $active.operation -cne $binding.operation -or
        $active.milestone -cne 'BKL-051' -or $active.coordinatorPid -ne $binding.guardianPid -or
        $original.pid -ne $binding.parentPid -or $original.callerPid -ne $binding.callerPid -or
        $original.creationFiletime.ToString() -cne $binding.parentCreationFiletime) {
        throw 'F06_CONSOLE_DECLARED_PARENT'
    }
    $parent = Get-Process -Id $binding.parentPid
    if ($parent.HasExited -or $parent.SessionId -ne $session -or
        $parent.StartTime.ToUniversalTime().ToFileTimeUtc().ToString() -cne $binding.parentCreationFiletime -or
        (Get-Process -Id $binding.guardianPid).HasExited) { throw 'F06_CONSOLE_ORIGINAL_PARENT' }
}

Assert-ConsoleBinding
$sha = [Security.Cryptography.SHA256]::Create()
$imageStream = [IO.File]::OpenRead($image)
try { $actualImage = [BitConverter]::ToString($sha.ComputeHash($imageStream)).Replace('-','').ToLowerInvariant() }
finally { $imageStream.Dispose(); $sha.Dispose() }
if ($process.Path -ine $image -or $actualImage -cne $imageHash) {
    throw 'F06_CONSOLE_IMAGE'
}
$root = [Windows.Automation.AutomationElement]::FromHandle($hwnd)
if ($root.Current.ProcessId -ne $process.Id) { throw 'F06_CONSOLE_UIA_ROOT' }
$byId = [Windows.Automation.PropertyCondition]::new($selectorProperty,$consoleId)
$byClass = [Windows.Automation.PropertyCondition]::new($selectorAlternative,$consoleClass)
$condition = [Windows.Automation.OrCondition]::new($byId,$byClass)
$matches = $root.FindAll([Windows.Automation.TreeScope]::Descendants,$condition)
if ($matches.Count -ne 1) { throw 'F06_CONSOLE_CONTROL_COUNT' }
$control = $matches[0]
if ($control.Current.ProcessId -ne $process.Id -or $control.Current.IsOffscreen -or
    $control.Current.ControlType -notin @([Windows.Automation.ControlType]::Edit,[Windows.Automation.ControlType]::Document)) {
    throw 'F06_CONSOLE_CONTROL_IDENTITY'
}
$pattern = $null
if ($control.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern,[ref]$pattern)) {
    $range = $pattern.DocumentRange
    if ($range.GetAttributeValue([Windows.Automation.TextPattern]::IsReadOnlyAttribute) -ne $true) {
        throw 'F06_CONSOLE_WRITABLE'
    }
    $content = $range.GetText(65537)
    $method = 'UIA_TEXT_PATTERN'
} elseif ($control.TryGetCurrentPattern([Windows.Automation.ValuePattern]::Pattern,[ref]$pattern)) {
    if (!$pattern.Current.IsReadOnly) {throw 'F06_CONSOLE_WRITABLE'}
    $content = $pattern.Current.Value
    $method = 'UIA_VALUE_PATTERN'
} else { throw 'F06_CONSOLE_NO_READ_PATTERN' }
if ([string]::IsNullOrWhiteSpace($content) -or [Text.Encoding]::UTF8.GetByteCount($content) -gt 65536) {
    throw 'F06_CONSOLE_CONTENT'
}
Assert-ConsoleBinding
[ordered]@{
    content=$content; method=$method; class=$control.Current.ClassName
    pid=$process.Id; hwnd=$hwnd.ToInt64().ToString(); creationFiletime=$binding.creationFiletime
    session=$session; operation=$binding.operation; reservation=$binding.reservation; request=$binding.request
} | ConvertTo-Json -Compress
