[CmdletBinding(SupportsShouldProcess)]
param([switch]$Apply)

$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED') {
    throw 'Eseguire esclusivamente su DSG-Shared.'
}

$version = Get-ItemProperty 'HKLM:\SOFTWARE\Microsoft\Windows NT\CurrentVersion'
$feature = Get-CimInstance Win32_OptionalFeature -Filter "Name='NetFx3'"
if ($null -eq $feature) {
    throw 'NetFx3 assente in inventario Windows.'
}
$identity = [Security.Principal.WindowsIdentity]::GetCurrent()
$principal = [Security.Principal.WindowsPrincipal]::new($identity)
$elevated = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
$processes = @(Get-CimInstance Win32_Process)
$science = @($processes | Where-Object Name -Match '^(PixInsight|qemu-system-.+)\.exe$')
$servicingRoot = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Component Based Servicing'
$updateRoot = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\WindowsUpdate\Auto Update'
$reboot = (Test-Path -LiteralPath "$servicingRoot\RebootPending") -or
          (Test-Path -LiteralPath "$updateRoot\RebootRequired")
$policy = 'HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\Policies\Servicing'
$wsus = 'HKLM:\SOFTWARE\Policies\Microsoft\Windows\WindowsUpdate'
$updateServices = @(Get-Service -Name 'bits','TrustedInstaller','wuauserv' |
    Sort-Object Name |
    Select-Object Name, @{n='Startup'; e={$_.StartType.ToString()}})
$packages = @(Get-ChildItem "$env:windir\servicing\Packages" -File -Filter '*NetFx3*.mum' |
    Select-Object -ExpandProperty Name | Sort-Object)
$localMetadata = @($packages | Where-Object { $_ -match '^Microsoft-Windows-NetFx3-(OC|OnDemand)-Package' })
$report = [ordered]@{
    schema = 'BKL051_F06_NETFX3_MAINTENANCE_V1'
    host = $env:COMPUTERNAME
    build = "$($version.CurrentBuildNumber).$($version.UBR)"
    baseBuild = ($version.BuildLabEx -split '\.')[0]
    elevated = $elevated
    netFx3StateBefore = [int]$feature.InstallState
    pendingRestartBefore = $reboot
    scienceProcesses = @($science | Select-Object Name, ProcessId, SessionId)
    configuredLocalSourcePolicy = (
        (Test-Path -LiteralPath $policy) -and ((Get-Item -LiteralPath $policy).GetValueNames() -contains 'LocalSourcePath')
    )
    configuredIntranetUpdatePolicy = (
        (Test-Path -LiteralPath $wsus) -and ((Get-Item -LiteralPath $wsus).GetValueNames() -contains 'WUServer')
    )
    mountedOpticalMedia = @(
        Get-CimInstance Win32_CDROMDrive | Where-Object MediaLoaded | Select-Object -ExpandProperty Drive
    )
    windowsServicing = $updateServices
    featurePackageManifests = $localMetadata
    payloadAvailabilityProved = $false
    installAttempted = $false
    restartRequested = $false
}
if (!$Apply) {
    $report | ConvertTo-Json -Depth 6
    return
}
if (!$elevated -or $science.Count -gt 0 -or $reboot) {
    throw 'Finestra di manutenzione non disponibile. Controllare elevazione, processi scientifici e riavvio pendente.'
}
if ([int]$version.CurrentBuildNumber -lt 26100 -or [int]$version.CurrentBuildNumber -ge 28000) {
    throw 'Canale NetFx3 diverso da quello verificato per questa VM.'
}
if ([int]$feature.InstallState -eq 1) {
    $report | ConvertTo-Json -Depth 6
    return
}
if (!$PSCmdlet.ShouldProcess('NetFx3 su DSG-Shared', 'Abilita tramite manutenzione Windows senza riavvio automatico')) {
    $report | ConvertTo-Json -Depth 6
    return
}
if (@(Get-CimInstance Win32_Process | Where-Object Name -Match '^(PixInsight|qemu-system-.+)\.exe$').Count) {
    throw 'È comparso un processo scientifico prima di abilitare NetFx3.'
}
$report.installAttempted = $true
$dism = Join-Path $env:SystemRoot 'System32\dism.exe'
& $dism /Online /English /Enable-Feature /FeatureName:NetFx3 /All /NoRestart | Out-Host
$exit = $LASTEXITCODE
$report.dismExitCode = $exit
$report.netFx3StateAfter = [int](Get-CimInstance Win32_OptionalFeature -Filter "Name='NetFx3'").InstallState
$report.pendingRestartAfter = ($exit -eq 3010) -or
    (Test-Path -LiteralPath "$servicingRoot\RebootPending") -or
    (Test-Path -LiteralPath "$updateRoot\RebootRequired")
$report | ConvertTo-Json -Depth 6
if ($exit -notin 0,3010) {
    throw "DISM ha restituito $exit."
}
if (!$report.pendingRestartAfter -and $report.netFx3StateAfter -ne 1) {
    throw 'Lo stato dopo DISM non conferma la funzionalità abilitata.'
}
