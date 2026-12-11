$ProgressPreference='SilentlyContinue'
$base='O:\BKL046-MARS-ZTF-V9-Preflight-Pacchetto-SCM-20261207'
$source=Join-Path $base 'Collauda-SCM-Sonda-v2.ps1'
$tokens=$errors=$null
$ast=[System.Management.Automation.Language.Parser]::ParseFile($source,[ref]$tokens,[ref]$errors)
if ($errors.Count -ne 0) {throw 'Wrapper v2 syntax failure'}
$subtree=@($ast.FindAll({
  param($node)
  $node -is [System.Management.Automation.Language.AssignmentStatementAst] -and
  ($node.Left.Extent.Text -ceq '$decoded' -or $node.Left.Extent.Text -ceq '$files')
},$true))
if ($subtree.Count -ne 2) {throw 'Unexpected parser test scope'}
$manifestBytes = [IO.File]::ReadAllBytes('O:\BKL046-MARS-ZTF-V9-Sonda-Collaudo-SCM-20261207\dist-pins.json')
. ([scriptblock]::Create(($subtree | ForEach-Object {$_.Extent.Text}) -join [Environment]::NewLine))
if ($files.Count -ne 13 -or $files[0] -is [array] -or $files[0].name -cne 'canale_osservatore_sonda.py') {
  throw 'Wrapper v2 could not enumerate the pinned manifest'
}
try {
  & ([scriptblock]::Create([IO.File]::ReadAllText($source)))
  throw 'Unexpected success of the ordinary-token wrapper'
} catch {
  if ($_.Exception.Message -cne 'ZTF_SCM_ADMIN_REQUIRED') { throw }
}
[ordered]@{
  schema='BKL046_SCM_WITNESS_POWERSHELL51_ARRAY_REPAIR_V1'
  revisedWrapperSha256=(Get-FileHash -LiteralPath $source).Hash.ToLowerInvariant()
  windowsPowerShell=$PSVersionTable.PSVersion.ToString()
  revisedManifestMembers=$files.Count
  originalInstalledWrapperChanged=$false
  ordinaryTokenStoppedBeforeServiceRegistration=$true
  elevatedExchangeTested=$false
} | ConvertTo-Json