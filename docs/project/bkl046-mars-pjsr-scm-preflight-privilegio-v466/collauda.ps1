$ErrorActionPreference='Stop'
$ProgressPreference='SilentlyContinue'
Set-Location 'O:\BKL046-MARS-PJSR-SCM-preflight-privilegio-v466'
. ([scriptblock]::Create([IO.File]::ReadAllText((Join-Path $PWD 'Verifica-Privilegio.ps1'))))
try { Confirm-MarsObserverPrivilege466; throw 'Debug consentito in prova ordinaria' }
catch {
    $why=$_.Exception.GetBaseException()
    if ($why -isnot [ComponentModel.Win32Exception] -or $why.NativeErrorCode -ne 1300) {throw}
}
if (![DsgMarsObserverToken466]::NoThreadToken()) {throw 'Token residuo dopo il rifiuto'}
[DsgMarsObserverToken466]::Confirm('SeChangeNotifyPrivilege')
if (![DsgMarsObserverToken466]::NoThreadToken()) {throw 'Token residuo dopo la prova'}
[ordered]@{schema='BKL046_MARS_PRE_REGISTRATION_PRIVILEGE_PROBE_V1';edition=$PSVersionTable.PSEdition;
  ordinaryDebugDenied=1300;actualThreadPrivilegeAndCleanup=$true;elevatedDebugTested=$false;
  scmChanged=$false} | ConvertTo-Json -Compress
