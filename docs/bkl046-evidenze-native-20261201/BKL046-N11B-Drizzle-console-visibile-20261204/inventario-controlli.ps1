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

function Inspect-Tree {
    Assert-ReadScope
    $desktop=[Windows.Automation.AutomationElement]::RootElement
    $filter=[Windows.Automation.PropertyCondition]::new([Windows.Automation.AutomationElement]::ProcessIdProperty,$processId)
    $windows=$desktop.FindAll([Windows.Automation.TreeScope]::Children,$filter)
    $candidate='(?i)console|terminal|process.?output|AHWContents'
    $result=@()
    foreach($win in $windows){
        $hwnd=[long]$win.Current.NativeWindowHandle
        if($hwnd -le 0){continue}
        $nodes=$win.FindAll([Windows.Automation.TreeScope]::Descendants,$filter)
        if($nodes.Count -gt 10000){throw 'PROBE_TREE_CAP'}
        $matches=@()
        $textCapable=0
        foreach($item in $nodes){
            $id=[string]$item.Current.AutomationId
            $class=[string]$item.Current.ClassName
            $probe=$null
            $hasText=$item.TryGetCurrentPattern([Windows.Automation.TextPattern]::Pattern,[ref]$probe)
            if($hasText){$textCapable++}
            if($id -match $candidate -or $class -match $candidate){
                $matches+= [pscustomobject]@{
                    selector=if($id -match $candidate){$id}else{$null}
                    class=if($class -match $candidate){$class}else{$null}
                    type=$item.Current.ControlType.ProgrammaticName
                    offscreen=$item.Current.IsOffscreen
                    textPattern=$hasText
                }
            }
        }
        $result+=[pscustomobject]@{
            isOriginalMainWindow=$hwnd -eq $window.ToInt64()
            descendantCount=$nodes.Count
            textProviders=$textCapable
            candidates=@($matches | Sort-Object selector,class,type -Unique)
        }
    }
    Assert-ReadScope
    @($result | Sort-Object isOriginalMainWindow,descendantCount)
}
$first=ConvertTo-Json -InputObject @(Inspect-Tree) -Compress -Depth 7
$second=ConvertTo-Json -InputObject @(Inspect-Tree) -Compress -Depth 7
[ordered]@{
    host=$env:COMPUTERNAME;reservation=$reservation;processId=$processId;session=$session;creationFiletime=[string]$created
    readbacksEqual=$first -ceq $second;windowTree=@((ConvertFrom-Json -InputObject $second));sentInput=$false;nativeExecutions=0
} | ConvertTo-Json -Compress -Depth 8