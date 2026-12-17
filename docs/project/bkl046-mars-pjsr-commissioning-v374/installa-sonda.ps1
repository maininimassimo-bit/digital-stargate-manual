[CmdletBinding()]
param(
    [ValidateSet('Inspect','Register')][string]$Mode='Inspect',
    [Parameter(Mandatory)][string]$ManifestSha256
)
$ErrorActionPreference='Stop'
if([Environment]::MachineName -ine 'DSG-SHARED'){throw 'PJSR_PROBE_INSTALL_HOST'}
$source='O:\BKL046-MARS-PJSR-commissioning-v374'
$payload=Join-Path $source 'payload'
$target='C:\Program Files\DSG-MARS-PJSR-1719-Control'
$service='DSGMarsPjsrIssuer'
$account='NT SERVICE\DSGMarsPjsrIssuer'
$sid='S-1-5-80-623455025-3015614041-2324537614-2483259741-915180139'

function Assert-Ordinary([string]$Path,[bool]$Directory) {
    $row=Get-Item -LiteralPath $Path -Force
    if([bool]$row.PSIsContainer -ne $Directory -or ($row.Attributes -band [IO.FileAttributes]::ReparsePoint)){
        throw 'PJSR_PROBE_INSTALL_OBJECT_TYPE'
    }
    return $row
}

$null=Assert-Ordinary 'O:\' $true
$null=Assert-Ordinary $source $true
$null=Assert-Ordinary $payload $true
$manifest=Join-Path $source 'commissioning-manifest.json'
$null=Assert-Ordinary $manifest $false
if($ManifestSha256 -cnotmatch '^[a-f0-9]{64}$' -or
   (Get-FileHash -LiteralPath $manifest).Hash -ine $ManifestSha256){throw 'PJSR_PROBE_INSTALL_MANIFEST_PIN'}
$spec=Get-Content -LiteralPath $manifest -Raw|ConvertFrom-Json
if($spec.schema -cne 'BKL046_MARS_PJSR_COMMISSIONING_PACKAGE_V1' -or
   $spec.serviceName -cne $service -or $spec.serviceSid -cne $sid -or $spec.start -cne 'Demand' -or
   $spec.configurationSha256 -cnotmatch '^[a-f0-9]{64}$' -or @($spec.files).Count -ne 799){
    throw 'PJSR_PROBE_INSTALL_MANIFEST_SCOPE'
}
$seen=[Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
foreach($entry in $spec.files){
    if($entry.path -cnotmatch '^(runtime/(node|python)/[A-Za-z0-9_.+ /-]+|service/([A-Za-z0-9_.-]+)|worker-config\.json|BKL046-MARS-PJSR-chiave-servizio-v370/([A-Za-z0-9_.-]+))$' -or
       $entry.path.Split('/') -contains '..' -or $entry.path.Split('/') -contains '.' -or
       !$seen.Add($entry.path) -or $entry.sha256 -cnotmatch '^[a-f0-9]{64}$'){
        throw 'PJSR_PROBE_INSTALL_MEMBER_SCOPE'
    }
    $item=Assert-Ordinary (Join-Path $payload $entry.path) $false
    if($item.Length -ne $entry.bytes -or (Get-FileHash -LiteralPath $item.FullName).Hash -ine $entry.sha256){
        throw 'PJSR_PROBE_INSTALL_MEMBER_PIN'
    }
}
foreach($entry in @('service/host_servizio.py','service/service_scm.py','service/service-config.json',
     'service/workload.py','worker-config.json','runtime/python/python.exe','runtime/node/node.exe')){
    if(!$seen.Contains($entry)){throw 'PJSR_PROBE_INSTALL_MEMBER_REQUIRED'}
}
if(((Get-FileHash -LiteralPath (Join-Path $payload 'service/service-config.json')).Hash -ine $spec.configurationSha256)){
    throw 'PJSR_PROBE_INSTALL_CONFIG_PIN'
}
$haveService=$null -ne (Get-Service -Name $service -ErrorAction SilentlyContinue)
if($Mode -eq 'Inspect'){
    [ordered]@{computer=[Environment]::MachineName;filesVerified=$seen.Count;manifestSha256=$ManifestSha256;
        serviceAlreadyPresent=$haveService;targetAlreadyPresent=(Test-Path -LiteralPath $target);
        registered=$false;serviceStarted=$false;canonicalWritten=$false} | ConvertTo-Json -Compress
    return
}

$principal=[Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
if(!$principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator) -or $PSVersionTable.PSEdition -ne 'Desktop'){
    throw 'PJSR_PROBE_INSTALL_ADMIN_REQUIRED'
}
if($haveService -or (Test-Path -LiteralPath $target)){throw 'PJSR_PROBE_INSTALL_NO_OVERWRITE'}
$null=Assert-Ordinary 'C:\Program Files' $true
$acl=[Security.AccessControl.DirectorySecurity]::new()
$dirSddl="O:BAG:BAD:P(A;OICI;FA;;;BA)(A;OICI;FA;;;SY)(A;OICI;0x1200a9;;;BU)(A;OICI;0x1200a9;;;$sid)"
$acl.SetSecurityDescriptorSddlForm($dirSddl)
$fileAcl=[Security.AccessControl.FileSecurity]::new()
$fileAcl.SetSecurityDescriptorSddlForm("O:BAG:BAD:P(A;;FA;;;BA)(A;;FA;;;SY)(A;;0x1200a9;;;BU)(A;;0x1200a9;;;$sid)")
$outAcl=[Security.AccessControl.DirectorySecurity]::new()
$outAcl.SetSecurityDescriptorSddlForm($dirSddl.Replace("(A;OICI;0x1200a9;;;$sid)","(A;OICI;0x1301bf;;;$sid)"))
function Access-Shape($Acl) {
    $raw=[Security.AccessControl.RawSecurityDescriptor]::new($Acl.GetSecurityDescriptorBinaryForm(),0)
    if($null -eq $raw.DiscretionaryAcl){throw 'PJSR_PROBE_INSTALL_DACL_MISSING'}
    $entries=@(foreach($ace in $raw.DiscretionaryAcl){
        '{0}|{1}|{2}|{3}' -f $ace.SecurityIdentifier.Value,([int]$ace.AceType),([int]$ace.AceFlags),$ace.AccessMask
    })
    return ('{0}|{1}|{2}' -f $raw.Owner.Value,$Acl.AreAccessRulesProtected,((@($entries)|Sort-Object)-join ';'))
}
function Assert-Access([string]$Entry,$Expected) {
    if((Access-Shape (Get-Acl -LiteralPath $Entry)) -cne (Access-Shape $Expected)){
        throw 'PJSR_PROBE_INSTALL_ACL_READBACK'
    }
}
function Ensure-ProtectedDirectories([string]$Relative) {
    $parent=$work
    foreach($part in $Relative.Split('/')){
        if(!$part){continue}
        $parent=Join-Path $parent $part
        $null=[IO.Directory]::CreateDirectory($parent,$acl)
        Assert-Access $parent $acl
    }
}
$work=Join-Path 'C:\Program Files' ('DSG-MARS-PJSR-commissioning-stage-'+[guid]::NewGuid().ToString('N'))
$null=[IO.Directory]::CreateDirectory($work,$acl)
$null=[IO.Directory]::CreateDirectory((Join-Path $work 'probe-output'),$outAcl)
foreach($entry in $spec.files){
    $outfile=Join-Path $work $entry.path
    $offset=$entry.path.LastIndexOf('/')
    if($offset -ge 0){Ensure-ProtectedDirectories $entry.path.Substring(0,$offset)}
    $original=[IO.File]::Open((Join-Path $payload $entry.path),'Open','Read','Read')
    try{
        $created=[IO.FileStream]::new($outfile,[IO.FileMode]::CreateNew,[Security.AccessControl.FileSystemRights]::Write,
            [IO.FileShare]::None,65536,[IO.FileOptions]::WriteThrough,$fileAcl)
        try{$original.CopyTo($created);$created.Flush($true)} finally{$created.Dispose()}
    }finally{$original.Dispose()}
    if((Get-FileHash -LiteralPath $outfile).Hash -ine $entry.sha256){throw 'PJSR_PROBE_INSTALL_COPY_READBACK'}
    Assert-Access $outfile $fileAcl
}
Assert-Access $work $acl
Assert-Access (Join-Path $work 'probe-output') $outAcl
[IO.Directory]::Move($work,$target)

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public static class DsgPjsrProbeInstall {
    [DllImport("advapi32",CharSet=CharSet.Unicode,SetLastError=true)]
    static extern IntPtr OpenSCManager(string host,string db,uint access);
    [DllImport("advapi32",CharSet=CharSet.Unicode,SetLastError=true)]
    static extern IntPtr CreateService(IntPtr db,string name,string display,uint access,uint type,uint start,uint error,
        string path,string group,IntPtr tag,string deps,string account,string password);
    [DllImport("advapi32",SetLastError=true)]
    static extern bool CloseServiceHandle(IntPtr handle);
    public static void Register(string name,string path,string account) {
        IntPtr scm=OpenSCManager(null,null,3);
        if(scm==IntPtr.Zero) throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
        try {
            IntPtr service=CreateService(scm,name,name,5,16,3,1,path,null,IntPtr.Zero,null,account,null);
            if(service==IntPtr.Zero) throw new System.ComponentModel.Win32Exception(Marshal.GetLastWin32Error());
            CloseServiceHandle(service);
        } finally { CloseServiceHandle(scm); }
    }
}
"@
$executable=Join-Path $target 'runtime\python\python.exe'
$entryPoint=Join-Path $target 'service\host_servizio.py'
$command='"{0}" -I -S -B "{1}" {2}' -f $executable,$entryPoint,$spec.configurationSha256
[DsgPjsrProbeInstall]::Register($service,$command,$account)
$row=Get-ItemProperty -LiteralPath ('HKLM:\SYSTEM\CurrentControlSet\Services\'+$service)
if($row.ImagePath -cne $command -or $row.ObjectName -ine $account -or
    $row.Start -ne 3 -or $row.Type -ne 16 -or (Get-Service -Name $service).Status -ne 'Stopped'){
    throw 'PJSR_PROBE_INSTALL_SCM_READBACK'
}
[ordered]@{computer=[Environment]::MachineName;filesVerified=$seen.Count;manifestSha256=$ManifestSha256;
    registered=$true;serviceStarted=$false;canonicalWritten=$false}|ConvertTo-Json -Compress
