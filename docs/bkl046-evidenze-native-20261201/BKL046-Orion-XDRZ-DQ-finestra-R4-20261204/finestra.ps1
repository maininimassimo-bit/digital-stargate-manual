param([string]$MarkerPath,[string]$StopPath,[string]$ReadyPath)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.Drawing
Add-Type -ReferencedAssemblies System.Windows.Forms -TypeDefinition @'
using System.Windows.Forms;
public sealed class XdrzReplicaWindow : Form {
    protected override bool ShowWithoutActivation { get { return true; } }
    protected override CreateParams CreateParams {
        get {
            CreateParams p = base.CreateParams;
            p.ExStyle |= 0x08000080;
            return p;
        }
    }
}
'@
$form = [XdrzReplicaWindow]::new()
$form.Text = 'BKL046 XDRZ evidence witness'
$form.ShowInTaskbar = $true
$form.StartPosition = 'Manual'
$form.Location = [Drawing.Point]::new(-2000,-2000)
$form.Size = [Drawing.Size]::new(860,165)
$box = [Windows.Forms.TextBox]::new()
$box.Multiline = $true
$box.ReadOnly = $true
$box.Dock = 'Fill'
$box.Text = 'Waiting for the replica receipt'
$form.Controls.Add($box)

$timer = [Windows.Forms.Timer]::new()
$timer.Interval = 80
$deadline = [DateTime]::UtcNow.AddSeconds(35)
$timer.Add_Tick({
    if ([IO.File]::Exists($StopPath) -or [DateTime]::UtcNow -gt $deadline) {
        $timer.Stop()
        $form.Close()
        return
    }
    if ([IO.File]::Exists($MarkerPath)) {
        $box.Text = [IO.File]::ReadAllText($MarkerPath)
    }
})
$form.Show()
[IO.File]::WriteAllText($ReadyPath,[string]$form.Handle.ToInt64(),[Text.Encoding]::ASCII)
$timer.Start()
[Windows.Forms.Application]::Run($form)
$timer.Dispose()
$form.Dispose()