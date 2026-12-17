param(
    [Parameter(Mandatory)][long]$WindowHandle,
    [Parameter(Mandatory)][int]$ProcessId
)

$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.UTF8Encoding]::new($false)
Add-Type -AssemblyName UIAutomationClient, UIAutomationTypes
$root = [Windows.Automation.AutomationElement]::FromHandle([IntPtr]::new($WindowHandle))
if ($null -eq $root -or $root.Current.ProcessId -ne $ProcessId -or $root.Current.IsOffscreen) {
    throw 'ConsoleWindowOwner'
}

$walker = [Windows.Automation.TreeWalker]::RawViewWalker
$queue = [Collections.Generic.Queue[Windows.Automation.AutomationElement]]::new()
$queue.Enqueue($root)
$count = 0
$values = [Collections.Generic.List[string]]::new()
while ($queue.Count) {
    $item = $queue.Dequeue()
    if ((++$count) -gt 256) { throw 'ConsoleTreeBudget' }
    if ($item.Current.ProcessId -ne $ProcessId) { continue }
    if (-not $item.Current.IsOffscreen) {
        $pattern = $null
        if ($item.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern, [ref]$pattern)) {
            $value = $pattern.DocumentRange.GetText(65537)
            if ($value.Length -gt 65536) { throw 'ConsoleTextBudget' }
            if ($value) { $values.Add($value) }
        } elseif ($item.TryGetCurrentPattern([Windows.Automation.ValuePattern]::Pattern, [ref]$pattern)) {
            if ($item.Current.IsPassword -ne $true) {
                $value = $pattern.Current.Value
                if ($value.Length -gt 65536) { throw 'ConsoleTextBudget' }
                if ($value) { $values.Add($value) }
            }
        }
    }
    $next = $walker.GetFirstChild($item)
    while ($null -ne $next) {
        if (($count + $queue.Count) -ge 256) { throw 'ConsoleTreeBudget' }
        $queue.Enqueue($next)
        $next = $walker.GetNextSibling($next)
    }
}
[ordered]@{ windowHandle = [string]$WindowHandle; pid = $ProcessId; candidates = $values.ToArray() } |
    ConvertTo-Json -Compress