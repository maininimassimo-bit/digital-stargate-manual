[CmdletBinding()]
param([ValidateSet('Inspect','Fixture')][string]$Mode='Inspect')
$ErrorActionPreference='Stop'
if([Environment]::MachineName -ine 'DSG-SHARED'){throw 'PJSR_CUSTODY_HOST'}
$control='C:\Program Files\DSG-MARS-PJSR-1719-Control'
$ledger=Join-Path $control 'claims'
$system='S-1-5-18'
$admins='S-1-5-32-544'
$users='S-1-5-32-545'

function Rule([string]$Sid,[int]$Flags,[int]$Access) {
    return "$Sid|$Flags|$Access"
}

function Assert-Descriptor($raw,[string]$Owner,[string[]]$Expected) {
    if($null -eq $raw.Owner -or $raw.Owner.Value -ne $Owner -or
       !($raw.ControlFlags -band [Security.AccessControl.ControlFlags]::DiscretionaryAclPresent) -or
       !($raw.ControlFlags -band [Security.AccessControl.ControlFlags]::DiscretionaryAclProtected) -or
       $null -eq $raw.DiscretionaryAcl){throw 'PJSR_CUSTODY_DESCRIPTOR'}
    $rules=@(foreach($ace in $raw.DiscretionaryAcl){
        if($ace -isnot [Security.AccessControl.CommonAce] -or $ace.IsCallback -or
           $ace.AceQualifier -ne [Security.AccessControl.AceQualifier]::AccessAllowed){
            throw 'PJSR_CUSTODY_ACE'
        }
        Rule $ace.SecurityIdentifier.Value ([int]$ace.AceFlags) $ace.AccessMask
    })
    if($rules.Count -ne $Expected.Count -or (($rules|Sort-Object) -join ';') -cne (($Expected|Sort-Object) -join ';')){
        throw 'PJSR_CUSTODY_ACE_SET'
    }
}

function Read-Descriptor([string]$Path) {
    $acl=Get-Acl -LiteralPath $Path
    return [Security.AccessControl.RawSecurityDescriptor]::new($acl.GetSecurityDescriptorBinaryForm(),0)
}

function Assert-Path([string]$Path,[bool]$Directory) {
    $item=Get-Item -LiteralPath $Path -Force
    if([bool]$item.PSIsContainer -ne $Directory -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
       $item.FullName -ine $Path){throw 'PJSR_CUSTODY_PATH'}
}

function Expected-Control([bool]$Directory,[string]$ServiceSid) {
    $inherit=if($Directory){3}else{0}
    $list=@((Rule $system $inherit 0x1F01FF),(Rule $admins $inherit 0x1F01FF),(Rule $users $inherit 0x1200A9))
    if($ServiceSid){$list+=Rule $ServiceSid $inherit 0x1200A9}
    return $list
}

function Expected-Ledger([string]$ServiceSid) {
    if($ServiceSid -notmatch '^S-1-5-80-(\d+-){4}\d+$'){throw 'PJSR_CUSTODY_SERVICE_SID'}
    # AddFile on this directory only. Child handles inherit read only and limited owner rights.
    return @((Rule $system 3 0x1F01FF),(Rule $admins 3 0x1F01FF),(Rule $ServiceSid 0 0x1200AB),
             (Rule $ServiceSid 9 0x120089),(Rule 'S-1-3-4' 9 0x20000))
}

if($Mode -eq 'Fixture'){
    $known='C:\Program Files\DSG-MARS-UI-control-v11'
    Assert-Path $known $true
    Assert-Descriptor (Read-Descriptor $known) $admins (Expected-Control $true '')
    $knownSid='S-1-5-80-1234-2345-3456-4567-5678'
    $expected=Expected-Ledger $knownSid
    $sddl="O:BAG:BAD:P(A;OICI;FA;;;BA)(A;OICI;FA;;;SY)(A;;0x1200ab;;;$knownSid)(A;OIIO;0x120089;;;$knownSid)(A;OIIO;RC;;;OW)"
    # A real protected directory and a prospective service DACL are checked separately.
    Assert-Descriptor ([Security.AccessControl.RawSecurityDescriptor]::new($sddl)) $admins $expected
    $bad=@(
        ($sddl+'(A;OICI;0x1301bf;;;BU)'),
        ($sddl.Replace('D:P','D:')),
        ($sddl.Replace('0x1200ab','0x1301bf')),
        ($sddl.Replace('O:BA','O:BU')),
        ($sddl+'(D;OICI;0x10000;;;AU)')
    )
    foreach($case in $bad){
        try {
            Assert-Descriptor ([Security.AccessControl.RawSecurityDescriptor]::new($case)) $admins $expected
            throw 'FIXTURE_ACCEPTED_INSECURE_ACL'
        } catch {
            if($_.Exception.Message -cnotmatch '^PJSR_CUSTODY_'){throw}
        }
    }
    [ordered]@{host=[Environment]::MachineName;knownProtectedDirectoryVerified=$true;
        servicePolicySimulated=$true;insecureDescriptorsRejected=$bad.Count;
        serviceInstalled=$false;installedControlQualified=$false;changed=$false} | ConvertTo-Json -Compress
    return
}

Assert-Path 'C:\Program Files' $true
Assert-Path $control $true
Assert-Path $ledger $true
$service=[Security.Principal.NTAccount]::new('NT SERVICE','DSGMarsPjsrIssuer')
$sid=$service.Translate([Security.Principal.SecurityIdentifier]).Value
Assert-Descriptor (Read-Descriptor $control) $admins (Expected-Control $true $sid)
Assert-Descriptor (Read-Descriptor $ledger) $admins (Expected-Ledger $sid)
$hashes=[ordered]@{}
foreach($name in 'configuration.json','launcher-manifest.json','trust.json','subject.json','arb.json','rq.json','enrollment.json'){
    $target=Join-Path $control $name
    Assert-Path $target $false
    Assert-Descriptor (Read-Descriptor $target) $admins (Expected-Control $false $sid)
    $hashes[$name]=(Get-FileHash -LiteralPath $target -Algorithm SHA256).Hash.ToLowerInvariant()
    Assert-Descriptor (Read-Descriptor $target) $admins (Expected-Control $false $sid)
}
Assert-Descriptor (Read-Descriptor $control) $admins (Expected-Control $true $sid)
Assert-Descriptor (Read-Descriptor $ledger) $admins (Expected-Ledger $sid)
[ordered]@{host=[Environment]::MachineName;installedControlQualified=$true;readOnlyVerification=$true;hashes=$hashes} |
    ConvertTo-Json -Compress
