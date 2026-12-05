
param(
    [Parameter(Mandatory)][int]$ProcessId,
    [Parameter(Mandatory)][string]$CreationFiletime,
    [Parameter(Mandatory)][long]$WindowHandle
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes

$expectedExe = 'C:\Program Files\PixInsight\bin\PixInsight.exe'
$expectedSha256 = '76D2339130B58BE3D112B66CAFC578D9F859D80C96842B2BA2DFBBDCDC8B2943'
$session = (Get-Process -Id $PID).SessionId

function Get-OriginalProcess {
    $observed = Get-Process -Id $ProcessId -ErrorAction Stop
    if ([string]($observed.StartTime.ToFileTimeUtc()) -cne $CreationFiletime -or
        $observed.SessionId -ne $session -or $observed.MainModule.FileName -ine $expectedExe) {
        throw 'QT_PROBE_ORIGINAL_PROCESS'
    }
    return $observed
}

$null = Get-OriginalProcess
if ((Get-FileHash -LiteralPath $expectedExe -Algorithm SHA256).Hash -cne $expectedSha256) {
    throw 'QT_PROBE_ORIGINAL_EXECUTABLE'
}

function Get-OwnedRoot {
    $item = [Windows.Automation.AutomationElement]::FromHandle([IntPtr]::new($WindowHandle))
    if ($null -eq $item -or $item.Current.ProcessId -ne $ProcessId -or
        [long]$item.Current.NativeWindowHandle -ne $WindowHandle -or $item.Current.IsOffscreen) {
        throw 'QT_PROBE_ORIGINAL_WINDOW'
    }
    return $item
}

$root = Get-OwnedRoot
$rootId = $root.GetRuntimeId() -join '.'
$walker = [Windows.Automation.TreeWalker]::RawViewWalker
$queue = [Collections.Generic.Queue[Windows.Automation.AutomationElement]]::new()
$queue.Enqueue($root)
$pages = [Collections.Generic.List[object]]::new()
$count = 0
while ($queue.Count) {
    $item = $queue.Dequeue()
    if ((++$count) -gt 256) { throw 'QT_PROBE_TREE_BUDGET' }
    $info = $item.Current
    if ($info.ProcessId -ne $ProcessId) { continue }

    if (!$info.IsOffscreen -and !$info.IsPassword) {
        $pattern = $null
        $text = $item.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern, [ref]$pattern)
        $pattern = $null
        $value = $item.TryGetCurrentPattern([Windows.Automation.ValuePattern]::Pattern, [ref]$pattern)
        $write = $value -and !$pattern.Current.IsReadOnly
        $pattern = $null
        $invoke = $item.TryGetCurrentPattern([Windows.Automation.InvokePattern]::Pattern, [ref]$pattern)
        if ($text -or $value -or $invoke) {
            $pages.Add([ordered]@{
                class = $info.ClassName
                type = $info.ControlType.ProgrammaticName
                automationId = $info.AutomationId
                runtimeId = $item.GetRuntimeId() -join '.'
                nativeHandle = [string]$info.NativeWindowHandle
                enabled = $info.IsEnabled
                text = $text
                writableValue = $write
                invoke = $invoke
            })
        }
    }

    $next = $walker.GetFirstChild($item)
    while ($null -ne $next) {
        if (($count + $queue.Count) -ge 256) { throw 'QT_PROBE_TREE_BUDGET' }
        $queue.Enqueue($next)
        $next = $walker.GetNextSibling($next)
    }
}

$null = Get-OriginalProcess
if (((Get-OwnedRoot).GetRuntimeId() -join '.') -cne $rootId) { throw 'QT_PROBE_WINDOW_CHANGED' }
[ordered]@{
    schema = 'BKL046_QT_PROVIDER_OBSERVATION_V1'
    executableSha256 = $expectedSha256.ToLowerInvariant()
    pid = $ProcessId
    creationFiletime = $CreationFiletime
    windowHandle = [string]$WindowHandle
    sessionId = $session
    inspected = $count
    candidates = $pages.ToArray()
} | ConvertTo-Json -Depth 4 -Compress

