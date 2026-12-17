param($Title,$MarkerPath)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName System.Windows.Forms
$form=[Windows.Forms.Form]::new()
$form.Text=$Title
$form.Width=800
$form.Height=220
$text=[Windows.Forms.TextBox]::new()
$text.Multiline=$true
$text.ReadOnly=$true
$text.Dock='Fill'
$text.Text='Waiting for the replica seal'
$form.Controls.Add($text)
$deadline=[DateTime]::UtcNow.AddSeconds(75)
$timer=[Windows.Forms.Timer]::new()
$timer.Interval=120
$timer.Add_Tick({
    if([IO.File]::Exists($MarkerPath)){
        $text.Text=[IO.File]::ReadAllText($MarkerPath)
    }
    if([DateTime]::UtcNow -gt $deadline){
        $timer.Stop()
        $form.Close()
    }
})
$timer.Start()
[void]$form.ShowDialog()
