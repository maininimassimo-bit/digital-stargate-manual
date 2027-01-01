param([string]$Marker,[string]$Offsets,[int]$FirstTable=-1)
if($Marker -notmatch '^BKL050-[a-f0-9-]{36}$'){throw "Invalid marker"}
[Console]::OutputEncoding=[Text.UTF8Encoding]::new($false)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName UIAutomationClient,UIAutomationTypes
$root=[System.Windows.Automation.AutomationElement]::RootElement
$children=[System.Windows.Automation.TreeScope]::Children
$descendants=[System.Windows.Automation.TreeScope]::Descendants
$any=[System.Windows.Automation.Condition]::TrueCondition
$windows=@($root.FindAll($children,$any) | Where-Object {$_.Current.Name.StartsWith($Marker)})
if($windows.Count -ne 1){throw "Expected one marked window, got $($windows.Count)"}
$window=$windows[0]
$match=New-Object System.Windows.Automation.PropertyCondition([System.Windows.Automation.AutomationElement]::IsGridPatternAvailableProperty,$true)
$tables=$window.FindAll($descendants,$match)

$offset=$Offsets.Split(',')
if($FirstTable -ge 0){
    if($FirstTable + $offset.Length -gt $tables.Count){throw "Missing selected grids"}
    $tables=@($tables | Select-Object -Skip $FirstTable -First $offset.Length)
}
if($offset.Length -ne $tables.Count){throw "Unexpected table count $($tables.Count) expected $($offset.Length) $($tables | ForEach-Object {$_.Current.Name})"}
$index=0
$results=foreach($table in $tables){
    $grid=$table.GetCurrentPattern([System.Windows.Automation.GridPattern]::Pattern)
    $height=$grid.Current.RowCount
    $width=$grid.Current.ColumnCount
    $label=[int]$offset[$index++]
    if($label -lt 0 -or $label -ge $width){throw "Invalid header position"}
    $cells=for($r=1;$r -lt $height;$r++){
        for($c=0;$c -lt $width;$c++){
            if($c -eq $label){continue}
            $cell=$grid.GetItem($r,$c)
            $item=$cell.GetCurrentPattern([System.Windows.Automation.TableItemPattern]::Pattern)
            $rows=$item.Current.GetRowHeaderItems()
            $cols=$item.Current.GetColumnHeaderItems()
            if($FirstTable -ge 0){
                # The PDF audit reports all mismatches before returning failure.
                $rowHeader=$grid.GetItem($r,$label)
                $columnHeader=$grid.GetItem(0,$c)
                [PSCustomObject]@{
                    row=$rowHeader.Current.Name
                    column=$columnHeader.Current.Name
                    value=$cell.Current.Name
                    rowCount=$rows.Length
                    columnCount=$cols.Length
                    rowMatch=($rows.Length -eq 1 -and $rows[0].Equals($rowHeader))
                    columnMatch=($cols.Length -eq 1 -and $cols[0].Equals($columnHeader))
                }
                continue
            }
            if($rows.Length -ne 1 -or $cols.Length -ne 1){throw "Missing or ambiguous header $r $c"}
            if(!$rows[0].Equals($grid.GetItem($r,$label)) -or !$cols[0].Equals($grid.GetItem(0,$c))){
                throw "Incorrect header association $r $c"
            }
            [PSCustomObject]@{row=$rows[0].Current.Name;column=$cols[0].Current.Name;value=$cell.Current.Name}
        }
    }
    [PSCustomObject]@{height=$height;width=$width;cells=@($cells)}
}
ConvertTo-Json -InputObject @($results) -Depth 5 -Compress
