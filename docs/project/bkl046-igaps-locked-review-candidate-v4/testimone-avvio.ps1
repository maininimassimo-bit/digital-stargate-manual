param($Marker, $Ready, [switch]$Ambiguous)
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
$form.Add_FormClosed({ [Windows.Forms.Application]::ExitThread() })
$form.Show()
if ($Ambiguous) {
    $second = [Windows.Forms.Form]::new()
    $second.Text = 'IGAPS competing window'
    $second.Show()
}
[IO.File]::WriteAllText($Ready, 'READY')
$timer = [Windows.Forms.Timer]::new()
$timer.Interval = if ($Ambiguous) { 6000 } else { 25000 }
$timer.Add_Tick({ $form.Close() })
$timer.Start()
[Windows.Forms.Application]::Run()