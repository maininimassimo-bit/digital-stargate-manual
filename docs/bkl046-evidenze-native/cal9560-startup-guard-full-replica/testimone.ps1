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

    public string OutputRoot;
    private static void PutNew(string file, byte[] raw) {
        using (var stream = new FileStream(file, FileMode.CreateNew, FileAccess.Write, FileShare.None)) {
            stream.Write(raw, 0, raw.Length);
            stream.Flush(true);
        }
    }
    private static string Pin(byte[] raw) {
        using (var sha = System.Security.Cryptography.SHA256.Create()) {
            return BitConverter.ToString(sha.ComputeHash(raw)).Replace("-", "").ToLowerInvariant();
        }
    }
    private string Deposit() {
        string input = Path.GetDirectoryName(Journal);
        byte[] manifest = File.ReadAllBytes(Path.Combine(input, "metrics.input"));
        byte[] binding = File.ReadAllBytes(Path.Combine(input, "binding.input"));
        string pin = Pin(manifest);
        PutNew(Path.Combine(OutputRoot, "binding.json"), binding);
        PutNew(Path.Combine(OutputRoot, "numerical", "uscite.json"), manifest);
        string seal = "{\"schema\":\"BKL046_SATURATION_NUMERICAL_SEAL_V1\",\"bindingSha256\":\"" + Pin(binding)
            + "\",\"manifestSha256\":\"" + pin + "\",\"cases\":32,\"checks\":160,\"apertureRefusals\":2}";
        PutNew(Path.Combine(OutputRoot, "numerical-seal.json"), System.Text.Encoding.UTF8.GetBytes(seal));
        return Terminal + " " + pin;
    }

    public void PublishStartup() {
        ConsoleBox.Text = "IGAPS startup witness" + Environment.NewLine + Deposit();
        PutNew(Path.Combine(Path.GetDirectoryName(Journal), "started-fixture"), new byte[0]);
    }
    protected override void WndProc(ref Message m) {
        if (m.Msg == 256 && m.WParam.ToInt64() == 13) {
            File.AppendAllText(Journal, Text + Environment.NewLine);
            ConsoleBox.Text = "IGAPS witness" + Environment.NewLine + Deposit();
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
$edit.OutputRoot = Join-Path (Split-Path -Parent $Journal) 'outputs'
$edit.Dock = 'Top'
$form.Controls.Add($transcript)
$form.Controls.Add($edit)
$timer = [Windows.Forms.Timer]::new()
$timer.Interval = 18000
$timer.Add_Tick({ $form.Close() })
$timer.Start()
$trialRoot = Split-Path -Parent $Journal
$script:bridgeProcess = $null
$bridgeLog = Join-Path $trialRoot 'bridge.log'
$autorun = [Windows.Forms.Timer]::new()
$autorun.Interval = 80
$autorun.Add_Tick({
    $jobFile = Join-Path $trialRoot 'bridge-job.json'
    if ($null -eq $script:bridgeProcess -and (Test-Path -LiteralPath $jobFile)) {
        $job = Get-Content -LiteralPath $jobFile -Raw | ConvertFrom-Json
        $nodeArgs = @(('"' + $job.script + '"'),'bridge',$job.policyBase64)
        $script:bridgeProcess = Start-Process -FilePath $job.node -ArgumentList $nodeArgs -PassThru `
            -RedirectStandardOutput $bridgeLog -RedirectStandardError (Join-Path $trialRoot 'bridge.stderr') -WindowStyle Hidden
        [void]$script:bridgeProcess.Handle
    }
    if ($null -ne $script:bridgeProcess -and $script:bridgeProcess.HasExited) {
        $autorun.Stop()
        $script:bridgeProcess.WaitForExit()
        if ($script:bridgeProcess.ExitCode -eq 0 -and
            (Select-String -LiteralPath $bridgeLog -Pattern 'BRIDGE_CONSUMED' -SimpleMatch -Quiet)) {
            $edit.PublishStartup()
        }
    }
})
$autorun.Start()
[void]$form.ShowDialog()



