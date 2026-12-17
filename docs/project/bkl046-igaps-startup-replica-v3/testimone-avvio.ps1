param($Marker)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
$form = [Windows.Forms.Form]::new()
$form.Text = 'IGAPS startup witness'
$form.Width = 620
$form.Height = 180
$console = [Windows.Forms.TextBox]::new()
$console.Multiline = $true
$console.ReadOnly = $true
$console.Dock = 'Fill'
$console.Text = "IGAPS witness" + [Environment]::NewLine + $Marker
$form.Controls.Add($console)
$timer = [Windows.Forms.Timer]::new()
$timer.Interval = 25000
$timer.Add_Tick({ $form.Close() })
$timer.Start()
[void]$form.ShowDialog()
