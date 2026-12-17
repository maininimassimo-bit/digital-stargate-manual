param($Title, $Journal, $Marker)
$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms
$code = @"
using System;
using System.IO;
using System.Windows.Forms;
public class IgapsWitnessEdit : TextBox {
    public TextBox ConsoleBox;
    public string Terminal;
    public string Journal;
    protected override void WndProc(ref Message m) {
        if (m.Msg == 256 && m.WParam.ToInt64() == 13) {
            File.AppendAllText(Journal, Text + Environment.NewLine);
            ConsoleBox.Text = "IGAPS witness" + Environment.NewLine + Terminal;
            m.Result = IntPtr.Zero;
            return;
        }
        base.WndProc(ref m);
    }
}
"@
Add-Type -ReferencedAssemblies System.Windows.Forms -TypeDefinition $code
$form = [Windows.Forms.Form]::new()
$form.Text = $Title
$form.Width = 730
$form.Height = 220
$transcript = [Windows.Forms.TextBox]::new()
$transcript.Multiline = $true
$transcript.ReadOnly = $true
$transcript.Dock = 'Fill'
$transcript.Text = 'Awaiting fixture command'
$edit = [IgapsWitnessEdit]::new()
$edit.ConsoleBox = $transcript
$edit.Terminal = $Marker
$edit.Journal = $Journal
$edit.Dock = 'Top'
$form.Controls.Add($transcript)
$form.Controls.Add($edit)
$timer = [Windows.Forms.Timer]::new()
$timer.Interval = 18000
$timer.Add_Tick({ $form.Close() })
$timer.Start()
[void]$form.ShowDialog()
