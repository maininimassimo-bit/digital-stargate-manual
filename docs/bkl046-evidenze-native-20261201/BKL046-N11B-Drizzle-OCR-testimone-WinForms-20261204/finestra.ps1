param([string]$Folder)
$ErrorActionPreference='Stop'
Import-Module -Name (Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Utility\Microsoft.PowerShell.Utility.psd1')
Import-Module -Name (Join-Path $PSHOME 'Modules\Microsoft.PowerShell.Management\Microsoft.PowerShell.Management.psd1')
Add-Type -AssemblyName System.Windows.Forms,System.Drawing
Add-Type -ReferencedAssemblies System.Windows.Forms -TypeDefinition @"
using System.Windows.Forms;
public sealed class N11BVisualFixtureWindow : Form {
    protected override bool ShowWithoutActivation { get { return true; } }
    protected override CreateParams CreateParams {
        get {
            CreateParams p = base.CreateParams;
            p.ExStyle |= 0x08000080;
            return p;
        }
    }
}
"@
$form=[N11BVisualFixtureWindow]::new()
$form.Text='N11B visual OCR fixture'
$form.ShowInTaskbar=$false
$form.StartPosition='Manual'
$form.Location=[Drawing.Point]::new(-2000,-2000)
$form.ClientSize=[Drawing.Size]::new(575,165)
$box=[Windows.Forms.TextBox]::new()
$box.Multiline=$true
$box.ReadOnly=$true
$box.Dock='Fill'
$box.BorderStyle='None'
$form.Controls.Add($box)
$script:font=$null
$timer=[Windows.Forms.Timer]::new()
$timer.Interval=50
$limit=[DateTime]::UtcNow.AddSeconds(115)
$script:seen=0
$timer.Add_Tick({
    if([IO.File]::Exists((Join-Path $Folder 'stop')) -or [DateTime]::UtcNow -gt $limit){
        $timer.Stop()
        $form.Close()
        return
    }
    $pending=Join-Path $Folder ('input-{0}.json' -f ($script:seen+1))
    if(-not [IO.File]::Exists($pending)){return}
    $opts=Get-Content -LiteralPath $pending -Raw|ConvertFrom-Json
    $nextFont=[Drawing.Font]::new('Consolas',[int]$opts.pixels,[Drawing.FontStyle]::Regular,[Drawing.GraphicsUnit]::Pixel)
    $box.Font=$nextFont
    if($null -ne $script:font){$script:font.Dispose()}
    $script:font=$nextFont
    $box.BackColor=if($opts.dark){[Drawing.Color]::FromArgb(30,30,30)}else{[Drawing.Color]::White}
    $box.ForeColor=if($opts.dark){[Drawing.Color]::White}else{[Drawing.Color]::Black}
    $box.Lines=[string[]]$opts.lines
    $box.Refresh()
    $script:seen++
    $ack=Join-Path $Folder ('ready-{0}.txt' -f $script:seen)
    [IO.File]::WriteAllText($ack,[string]$form.Handle.ToInt64(),[Text.Encoding]::ASCII)
})
try {
    $form.Show()
    $timer.Start()
    [Windows.Forms.Application]::Run($form)
} finally {
    $timer.Dispose()
    $form.Dispose()
    if($null -ne $script:font){$script:font.Dispose()}
}
