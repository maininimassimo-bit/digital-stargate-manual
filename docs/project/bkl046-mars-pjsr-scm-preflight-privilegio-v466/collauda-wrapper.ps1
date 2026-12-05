$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
Set-Location 'O:\BKL046-MARS-PJSR-SCM-preflight-privilegio-v466'
$path=Join-Path $PWD 'Esegui-Sonda-Osservata.ps1'
$tokens=$null
$errors=$null
$ast=[Management.Automation.Language.Parser]::ParseFile($path,[ref]$tokens,[ref]$errors)
if ($errors.Count) {throw 'Sintassi wrapper'}
$custody=@($ast.FindAll({param($n) $n -is [Management.Automation.Language.CommandAst] -and $n.GetCommandName() -ceq 'Invoke-MarsProductionCustody'},$true))
if ($custody.Count -ne 1 -or $custody[0].CommandElements[-1].ScriptBlock.EndBlock.Statements[0].Extent.Text.Trim() -cne 'Confirm-MarsObserverPrivilege466') {
    throw 'La prova di privilegio non precede il flusso mutante'
}
$run=[scriptblock]::Create([IO.File]::ReadAllText($path))
$inspect=(& $run -Mode Inspect) | ConvertFrom-Json
if ($inspect.sourceFilesVerified -ne 800 -or $inspect.servicePresent -or $inspect.targetPresent) {throw 'Inspect difforme'}
try {& $run -Mode RegisterAndRun;throw 'Avvio consentito dal token ordinario'}
catch {if ($_.Exception.Message -cne 'PJSR_ONE_SHOT_DESKTOP_ADMIN') {throw}}
[ordered]@{schema='BKL046_MARS_PRE_REGISTRATION_ORDER_V1';edition=$PSVersionTable.PSEdition;
  privilegeFirstWithinHeldCustody=$true;ordinaryTokenDenied=$true;sourceFiles=800;scmChanged=$false} | ConvertTo-Json -Compress
