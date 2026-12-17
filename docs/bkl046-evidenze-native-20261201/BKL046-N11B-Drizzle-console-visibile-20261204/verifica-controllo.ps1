$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
if($env:COMPUTERNAME -ine 'DSG-SHARED'){throw 'PROBE_HOST'}
Add-Type -AssemblyName UIAutomationClient
Add-Type -AssemblyName UIAutomationTypes
$state='K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state'
$reservation='fe07f35f-ab77-430a-87b7-a529f2187768'
$expected='DD924326222921E870FF0D2DFEB41D82F353358127F3F5000EA76C7ED24107A9'
$originalExpected='628532C6A7483FDFB55B38693C9E7F45ABEE9BF153FF23A75F9068F45F143AD4'
$processId=12004
$window=[IntPtr]66816
$created=[long]134407791390663560
$session=2
$automationId='pi::PixInsightApplication.MWContainer.MWContainer.AHWContainer.AHWContents.CWContainer.CWConsole'
$consoleClass='CWConsole'
function Assert-ReadScope {
    $p=Get-Process -Id $processId -ErrorAction Stop
    if($p.ProcessName -ne 'PixInsight' -or $p.SessionId -ne $session -or
       (Get-Process -Id $PID).SessionId -ne $session -or $p.MainWindowHandle -ne $window -or
       $p.StartTime.ToUniversalTime().ToFileTimeUtc() -ne $created){throw 'PROBE_IDENTITY'}
    $r=Get-Content -LiteralPath (Join-Path $state 'active.json') -Raw | ConvertFrom-Json
    if($r.reservation -cne $reservation -or $r.operation -cne 'BKL046_MARS_UI_QUALIFICATION_DSG_SHARED_1719_001' -or
       (Test-Path -LiteralPath (Join-Path $state "$reservation-released.json"))){throw 'PROBE_RESERVATION'}
    foreach($name in 'active.json',"$reservation-acquired.json"){
        if((Get-FileHash -LiteralPath (Join-Path $state $name)).Hash -cne $expected){throw 'PROBE_REGISTRY_PIN'}
    }
    if((Get-FileHash -LiteralPath (Join-Path $state "$reservation-original.json")).Hash -cne $originalExpected){throw 'PROBE_ORIGINAL_PIN'}
}
function Read-ConsoleMetadata {
    Assert-ReadScope
    $root=[Windows.Automation.AutomationElement]::FromHandle($window)
    if($root.Current.ProcessId -ne $processId -or [long]$root.Current.NativeWindowHandle -ne $window.ToInt64()){
        throw 'PROBE_WINDOW_OWNER'
    }
    $byId=[Windows.Automation.PropertyCondition]::new([Windows.Automation.AutomationElement]::AutomationIdProperty,$automationId)
    $byClass=[Windows.Automation.PropertyCondition]::new([Windows.Automation.AutomationElement]::ClassNameProperty,$consoleClass)
    $either=[Windows.Automation.OrCondition]::new($byId,$byClass)
    $items=$root.FindAll([Windows.Automation.TreeScope]::Descendants,$either)
    $summary=[ordered]@{
        matches=$items.Count;matchedByAutomationId=$false;matchedByClass=$false;pattern=$null
        elementsBelongToOriginal=$true;characters=$null;sha256=$null;markerN11BPresent=$null
    }
    foreach($entry in $items){
        if($entry.Current.ProcessId -ne $processId){$summary.elementsBelongToOriginal=$false}
    }
    if($items.Count -eq 1 -and $summary.elementsBelongToOriginal){
        $item=$items.Item(0)
        $summary.matchedByAutomationId=$item.Current.AutomationId -ceq $automationId
        $summary.matchedByClass=$item.Current.ClassName -ceq $consoleClass
        $pattern=$null
        $text=$null
        if($item.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern,[ref]$pattern)){
            $summary.pattern='Text'
            $text=$pattern.DocumentRange.GetText(262145)
        } elseif($item.TryGetCurrentPattern([Windows.Automation.ValuePattern]::Pattern,[ref]$pattern)){
            $summary.pattern=if($pattern.Current.IsReadOnly){'ValueReadOnly'}else{'ValueWritableDeclined'}
            if($pattern.Current.IsReadOnly){$text=$pattern.Current.Value}
        }
        if($null -ne $text){
            if($text.Length -gt 262144){throw 'PROBE_CONSOLE_CAP'}
            $bytes=[Text.Encoding]::UTF8.GetBytes($text)
            $sha=[Security.Cryptography.SHA256]::Create()
            try { $summary.sha256=[BitConverter]::ToString($sha.ComputeHash($bytes)).Replace('-','').ToLowerInvariant() }
            finally { $sha.Dispose() }
            $summary.characters=$text.Length
            $summary.markerN11BPresent=$text.Contains('DSG_N11B_DONE ')
        }
    }
    Assert-ReadScope
    $summary
}
$first=Read-ConsoleMetadata | ConvertTo-Json -Compress
$second=Read-ConsoleMetadata | ConvertTo-Json -Compress
[ordered]@{
    host=$env:COMPUTERNAME;reservation=$reservation;processId=$processId;session=$session;creationFiletime=[string]$created
    readbacksEqual=$first -ceq $second;console=$second | ConvertFrom-Json;sentInput=$false;nativeExecutions=0
} | ConvertTo-Json -Compress -Depth 6