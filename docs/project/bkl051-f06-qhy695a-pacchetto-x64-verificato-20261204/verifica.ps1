param(
    [Parameter(Mandatory=$true)][string]$DriverRoot,
    [Parameter(Mandatory=$true)][string]$AscomRoot,
    [Parameter(Mandatory=$true)][string]$AscomInstaller,
    [Parameter(Mandatory=$true)][string]$SignTool,
    [Parameter(Mandatory=$true)][string]$Scratch,
    [Parameter(Mandatory=$true)][string]$Report
)
$ErrorActionPreference='Stop'
function Get-Pin($Path){
    (Get-FileHash -LiteralPath $Path).Hash.ToLowerInvariant()
}
function Get-Signature($Path){
    $s=Get-AuthenticodeSignature -LiteralPath $Path
    [ordered]@{
        name=(Split-Path -Leaf $Path)
        bytes=(Get-Item -LiteralPath $Path).Length
        sha256=Get-Pin $Path
        authenticode=[string]$s.Status
        publisher=$s.SignerCertificate.Subject
    }
}
function Invoke-Check([string[]]$Arguments){
    $output=@(& $SignTool @Arguments 2>&1 | ForEach-Object {$_.ToString()})
    $status=$LASTEXITCODE
    [ordered]@{
        exit=$status
        missingMember=($output -join [char]10) -match 'File not found in the specified catalog'
    }
}
$tool=Get-Signature $SignTool
if($tool.sha256 -cne '0d0189af3356554a462c2a60d0d59f6006b68d743f5c0cc93c530b083706f075' -or
   $tool.authenticode -cne 'Valid' -or $tool.publisher -notmatch 'CN=Microsoft Corporation'){
    throw 'Identita SignTool difforme.'
}
if(Test-Path -LiteralPath $Scratch){throw 'Scratch gia presente.'}
$null=New-Item -ItemType Directory -Path $Scratch
$inf=Join-Path $DriverRoot 'QHYCameras.inf'
$cat=Join-Path $DriverRoot 'QHYCamerasx64.cat'
if((Get-Pin $cat) -cne 'efc43db770219354e105289eff097bfb059553b81f2ed6a0894c656a468356ae' -or
   (Get-Pin $inf) -cne '61ceec8e5d431505f88ba9d51530008ce4e136750efe760ec8cf1a99bd3779bd'){
    throw 'INF o catalogo diverso dal confronto precedente.'
}
$catalog=Invoke-Check @('verify','/q','/kp',$cat)
if($catalog.exit -ne 0){throw 'Catalogo non accettato dalla policy kernel.'}
$members=foreach($leaf in 'QHYCameras.inf','x86_64\QHYCameras_FW.sys','x86_64\QHYCameras_IO.sys'){
    $f=Join-Path $DriverRoot $leaf
    $check=Invoke-Check @('verify','/q','/kp','/c',$cat,$f)
    if($check.exit -ne 0){throw "Membro firmato non verificato: $leaf"}
    [ordered]@{path=$leaf;signature=Get-Signature $f;catalogVerification=$check}
}
$extras=foreach($leaf in 'x86_64\WdfCoInstaller01009.dll','DrvInst.dll','DrvUninst.exe'){
    $f=Join-Path $DriverRoot $leaf
    $check=Invoke-Check @('verify','/q','/kp','/c',$cat,$f)
    if($check.exit -ne 1 -or !$check.missingMember){throw "Controllo di appartenenza inatteso per $leaf"}
    [ordered]@{path=$leaf;signature=Get-Signature $f;catalogVerification=$check}
}
$source=[IO.File]::ReadAllText($inf)
$wdfBlocks=foreach($arm in '1ST','2ND'){
    $prefix="QHYCCD_$arm"
    $match=[regex]::Match($source,'(?ims)^\['+$prefix+'\.NTamd64\.CoInstallers\]\s*\r?\n(?<body>.*?)(?=^\[|\z)')
    if(!$match.Success -or $match.Groups['body'].Value -notmatch '(?im)^\s*AddReg\s*=\s*CoInstaller_AddReg\s*$' -or
        $match.Groups['body'].Value -match '(?im)^\s*CopyFiles\s*='){
        throw "Sezione co-installer inattesa per $arm"
    }
    $arm
}
if($source -notmatch '(?im)^\s*HKR,,CoInstallers32,[^,]+,\s*"WdfCoInstaller01009\.dll,WdfCoInstaller"\s*$'){
    throw 'Registrazione co-installer non verificata.'
}
$bad=Join-Path $Scratch 'QHYCameras.inf'
[IO.File]::WriteAllBytes($bad,[IO.File]::ReadAllBytes($inf))
[IO.File]::AppendAllText($bad,([string][char]13+[char]10)+'; catalog membership negative control')
$mut=Invoke-Check @('verify','/q','/kp','/c',$cat,$bad)
if($mut.exit -ne 1 -or !$mut.missingMember){throw 'INF alterato non respinto come atteso.'}
$badDriver=Join-Path $Scratch 'QHYCameras_FW.sys'
$changed=[IO.File]::ReadAllBytes((Join-Path $DriverRoot 'x86_64\QHYCameras_FW.sys'))
$changed[4096]=$changed[4096] -bxor 1
[IO.File]::WriteAllBytes($badDriver,$changed)
$badPe=Invoke-Check @('verify','/q','/kp','/c',$cat,$badDriver)
if($badPe.exit -ne 1 -or !$badPe.missingMember){throw 'Driver alterato non respinto come atteso.'}
$ascom=foreach($leaf in 'ASCOM.QHYCCD.Camera.dll','ASCOM.QHYCCD_CAM2.Camera.dll','ASCOM.QHYCCD_GUIDER.Camera.dll','x64\qhyccd1.dll','x64\qhyccd2.dll','x64\qhyccdguider.dll'){
    [ordered]@{path=$leaf;signature=Get-Signature (Join-Path $AscomRoot $leaf)}
}
$ascomSetup=Get-Signature $AscomInstaller
if($ascomSetup.sha256 -cne 'bea5868ed618537dd908617e8b69065072b3afce97c8c726bf1fb1bce22d1830'){
    throw 'Installatore ASCOM difforme.'
}
$wdfPath='C:\Windows\System32\WdfCoInstaller01009.dll'
$displayStatus=@(Get-PnpDevice -PresentOnly | Where-Object InstanceId -Match '^USB\\VID_1618&PID_695[23](?:[\\&]|$)').Count
$result=[ordered]@{
    schema='BKL051_F06_QHY695A_AMD64_SIGNED_CATALOG_COVERAGE_V1'
    sdk=@{version='10.0.26100.9457';packageSha256='4c2e0d85f3490e7f7c065c35b4c47fe913b1bc9627e9711ae349b2cdc7edc791';signTool=$tool}
    catalog=[ordered]@{signature=Get-Signature $cat;kernelVerification=$catalog}
    coveredMembers=@($members)
    vendorFilesOutsideCatalog=@($extras)
    coInstaller=[ordered]@{
        registeredByAmd64Arms=@($wdfBlocks)
        copiedByAmd64CoInstallerInfSection=$false
        alreadyInSystem32=Test-Path -LiteralPath $wdfPath
    }
    ascomInstaller=$ascomSetup
    ascomInspectedLibraries=@($ascom)
    negativeControls=[ordered]@{alteredInf=$mut;alteredFirmware=$badPe}
    usbDevicesPresent=$displayStatus
    driverStoreChanged=$false
    ascomRegistered=$false
    admissionRequested=$false
    pixInsightStarted=$false
}
$bytes=[Text.UTF8Encoding]::new($false).GetBytes(($result|ConvertTo-Json -Depth 10)+[char]10)
$handle=[IO.File]::Open($Report,'CreateNew','Write','None')
try{$handle.Write($bytes,0,$bytes.Length);$handle.Flush($true)}finally{$handle.Dispose()}
