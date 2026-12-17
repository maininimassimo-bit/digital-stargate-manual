param(
    [Parameter(Mandatory=$true)][string]$Staging,
    [Parameter(Mandatory=$true)][string]$Report
)

$ErrorActionPreference='Stop'
$root='\\172.30.246.1\DSG-K-Work$'
$stable=Join-Path $root 'BKL051-F06-QHY695A-pacchetti-ufficiali-20261204'
$compare=Join-Path $root 'BKL051-F06-QHY695A-confronto-driver-20261204'
$lab=Join-Path $env:LOCALAPPDATA 'DSG-QHY-diagnosi-fac1c00ca4e144d79b661b73364a2c58'
$extractor=Join-Path $lab 'bin\innoextract.exe'
if((Get-FileHash -LiteralPath $extractor).Hash -ine '946BD06D8B3722A791FEA4D84F496139EEF6FAEF61640924CB72F5F1998A68E1'){
    throw 'Estrattore diverso dalla copia verificata con OpenPGP.'
}
if(Test-Path -LiteralPath $Staging){throw 'Staging gia presente.'}
$null=New-Item -ItemType Directory -Path $Staging
if(-not ('DsgQhyDriverCompareSignature' -as [type])){
    Add-Type -TypeDefinition @'
using System;
using System.Runtime.InteropServices;
public static class DsgQhyDriverCompareSignature {
    [StructLayout(LayoutKind.Sequential, CharSet = CharSet.Unicode)]
    public struct Signer {
        public uint Size;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string Catalog;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string Name;
        [MarshalAs(UnmanagedType.ByValTStr, SizeConst = 260)] public string Version;
        public uint Score;
    }
    [DllImport("setupapi.dll", CharSet = CharSet.Unicode, SetLastError = true)]
    private static extern bool SetupVerifyInfFile(string infName, IntPtr alternatePlatform, ref Signer signer);
    public static Signer Verify(string path, out uint code) {
        Signer signer = new Signer();
        signer.Size = (uint)Marshal.SizeOf(typeof(Signer));
        code = SetupVerifyInfFile(path, IntPtr.Zero, ref signer) ? 0u : unchecked((uint)Marshal.GetLastWin32Error());
        return signer;
    }
}
'@
}

function Get-Signature([string]$Path) {
    $sign=Get-AuthenticodeSignature -LiteralPath $Path
    [ordered]@{
        name=(Split-Path -Leaf $Path)
        bytes=(Get-Item -LiteralPath $Path).Length
        sha256=(Get-FileHash -LiteralPath $Path).Hash.ToLowerInvariant()
        authenticode=[string]$sign.Status
        publisher=$sign.SignerCertificate.Subject
        timestampPublisher=$sign.TimeStamperCertificate.Subject
    }
}

function Test-Inf([string]$Path) {
    $result=[uint32]0
    $signer=[DsgQhyDriverCompareSignature]::Verify($Path,[ref]$result)
    [ordered]@{
        result=('0x{0:X8}' -f $result)
        catalog=[IO.Path]::GetFileName($signer.Catalog)
        signer=$signer.Name
        score=$signer.Score
    }
}

$packages=@(
    @{track='stablePrevious';directory=$compare;file='QHYCCD_Win_AllInOne.24.01.09.17.exe';source='https://www.qhyccd.com/file/repository/publish/AllInOne/240109/QHYCCD_Win_AllInOne.24.01.09.17.exe'},
    @{track='stable';directory=$stable;file='QHYCCD_Win_AllInOne.24.12.27.10.exe';source='https://www.qhyccd.com/file/repository/publish/AllInOne/24.12.27/QHYCCD_Win_AllInOne.24.12.27.10.exe'},
    @{track='beta';directory=$compare;file='QHYCCD_Win_AllInOne.26.06.03.16.exe';source='https://www.qhyccd.com/file/repository/publish/AllInOne/26.06.03/QHYCCD_Win_AllInOne.26.06.03.16.exe'}
)
$reports=foreach($package in $packages){
    $allInOne=Join-Path $package.directory $package.file
    $expected=@{
        stablePrevious='59790c48765d0e17c29db6d61a223e57668bcba824acde08d0baa103b1254e8f'
        stable='5f733f7f0b0102962c94fcc7a8f636b1098f477d8bf842ff92c0c124e2a6f87b'
        beta='d86a0e8874b992f3cbdef1d9e14bf4aaf2a1b5f86cdfa3a7083f69e9eca56a89'
    }
    if((Get-FileHash -LiteralPath $allInOne).Hash -ine $expected[$package.track]){
        throw "Involucro difforme per $($package.track)."
    }
    $stage=Join-Path $Staging $package.track
    $listing=@(& $extractor --quiet --list $allInOne)
    if($LASTEXITCODE -ne 0){throw "Inventario AllInOne fallito per $($package.track)."}
    $names=@(
        foreach($line in $listing){
            foreach($match in [regex]::Matches($line,'"([^"]+\.exe)"','IgnoreCase')){
                $leaf=Split-Path -Leaf $match.Groups[1].Value
                if($leaf -match '^QHYCamerasDriver-.*(?:Windows10|Windows11).*\.exe$'){$leaf}
            }
        }
    ) | Sort-Object -Unique
    $names=@($names)
    if(@($names).Count -ne 1){throw "Driver di sistema Windows 10/11 non univoco per $($package.track): $names"}
    & $extractor --silent --extract --include $names[0] --output-dir $stage $allInOne
    if($LASTEXITCODE -ne 0){throw "Estrazione AllInOne fallita per $($package.track)."}
    $driverFiles=@(Get-ChildItem -LiteralPath $stage -Recurse -Filter $names[0] -File)
    if($driverFiles.Count -ne 1){throw 'Driver non trovato o ambiguo.'}
    $driver=$driverFiles[0]
    $inner=Join-Path $stage 'inspect'
    $contents=@(& $extractor --quiet --list $driver.FullName)
    if($LASTEXITCODE -ne 0){throw 'Inventario driver interno fallito.'}
    $infNames=@('QHY695A','QHYCameras'|Where-Object {($contents -join [char]10) -match ('(?im)"app\\driver\\'+[regex]::Escape($_)+'\.inf"')})
    if($infNames.Count -ne 1){throw "INF x64 non identificato per $($package.track)."}
    $driverName=$infNames[0]
    $infName="$driverName.inf"
    $catName=$driverName+'x64.cat'
    $fwName=$driverName+'_FW.sys'
    $ioName=$driverName+'_IO.sys'
    & $extractor --silent --extract -I $infName -I $catName -I $fwName -I $ioName --output-dir $inner $driver.FullName
    if($LASTEXITCODE -ne 0){throw "Estrazione QHY695A fallita per $($package.track)."}
    $payload=Join-Path $inner 'app\driver'
    $inf=Join-Path $payload $infName
    $cat=Join-Path $payload $catName
    $fw=Join-Path $payload "x86_64\$fwName"
    $io=Join-Path $payload "x86_64\$ioName"
    $ids=@('USB\VID_1618&PID_6952','USB\VID_1618&PID_6953')
    $infText=[IO.File]::ReadAllText($inf)
    $amd64=[regex]::Match($infText,'(?ims)^\[[^\]\r\n]+\.NTamd64\]\s*\r?\n(?<rows>.*?)(?=^\[|\z)')
    if(!$amd64.Success){throw "Sezione hardware AMD64 assente per $($package.track)."}
    foreach($id in $ids){
        $pattern='(?im)^[^;\r\n][^\r\n]*,\s*'+[regex]::Escape($id)+'\s*(?:;[^\r\n]*)?$'
        if($amd64.Groups['rows'].Value -notmatch $pattern){throw "ID USB AMD64 assente per $($package.track): $id"}
    }
    $versions=@(Select-String -LiteralPath $inf -Pattern '^\s*DriverVer\s*=(.+)$')
    if($versions.Count -ne 1){throw 'DriverVer non univoco.'}
    $ver=$versions[0].Matches[0].Groups[1].Value.Trim()
    $infSignature=Test-Inf $inf
    $negative=Join-Path $stage 'negative'
    $null=New-Item -ItemType Directory -Path $negative
    Copy-Item -LiteralPath $inf,$cat -Destination $negative
    $mutated=Join-Path $negative $infName
    [IO.File]::AppendAllText($mutated,([string][char]13+[char]10)+'; signature negative-control')
    $badSignature=Test-Inf $mutated
    if($badSignature.result -ne '0x800B0100'){throw "Controllo negativo inatteso: $($badSignature.result)"}
    [ordered]@{
        track=$package.track
        source=$package.source
        wrapper=Get-Signature $allInOne
        systemDriverSetup=Get-Signature $driver.FullName
        driverVer=$ver
        exactHardwareIds=$ids
        infSha256=(Get-FileHash -LiteralPath $inf).Hash.ToLowerInvariant()
        catalog=Get-Signature $cat
        x64Firmware=Get-Signature $fw
        x64Io=Get-Signature $io
        infSetupApi=$infSignature
        alteredInfSetupApi=$badSignature
    }
}
$control=Test-Inf 'C:\Windows\INF\usb.inf'
if($control.result -ne '0x00000000'){throw "Controllo Windows inbox non valido: $($control.result)"}
$result=[ordered]@{
    schema='BKL051_F06_QHY695A_DRIVER_RELEASE_COMPARISON_V1'
    records=@($reports)
    inboxControl=[ordered]@{name='usb.inf';verification=$control}
    matchingPresentDevices=@(Get-PnpDevice -PresentOnly | Where-Object InstanceId -Match '^USB\\VID_1618&PID_695[23](?:[\\&]|$)').Count
    driverInstalled=$false
    admissionRequested=$false
    pixInsightStarted=$false
}
$bytes=[Text.UTF8Encoding]::new($false).GetBytes(($result|ConvertTo-Json -Depth 10)+[char]10)
$handle=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$handle.Write($bytes,0,$bytes.Length);$handle.Flush($true)}finally{$handle.Dispose()}
