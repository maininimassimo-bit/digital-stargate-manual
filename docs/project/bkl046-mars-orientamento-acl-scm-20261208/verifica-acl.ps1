function Get-OrientationAclSpec {
    param(
        [Parameter(Mandatory)][string]$ControllerSid,
        [Parameter(Mandatory)][string]$ServiceSid,
        [Parameter(Mandatory)][ValidateSet('pending','consumed')][string]$Role
    )

    if ($ControllerSid -cnotmatch '^S-1-5-5-[0-9]+-[0-9]+$' -or
        $ServiceSid -cnotmatch '^S-1-5-80-(?:[0-9]+-){4}[0-9]+$') {
        throw 'ZTF_ACL_PRINCIPALS'
    }

    $common = 'D:P(A;OICI;FA;;;SY)(A;OICI;FA;;;BA)(A;OICI;RC;;;OW)'
    if ($Role -eq 'pending') {
        return $common + "(A;OICI;0x1201bf;;;$ControllerSid)(A;OICI;0x1200a9;;;$ServiceSid)"
    }

    return $common + "(A;OICI;0x1201bf;;;$ServiceSid)"
}

function Get-OrientationAclTuples {
    param([Parameter(Mandatory)][Security.AccessControl.RawAcl]$Dacl)

    foreach ($ace in $Dacl) {
        if ($ace -isnot [Security.AccessControl.CommonAce] -or
            $ace.AceType -ne [Security.AccessControl.AceType]::AccessAllowed -or
            $ace.IsCallback) {
            throw 'ZTF_ACL_ACE_TYPE'
        }
        '{0}|{1:X8}|{2:X2}' -f $ace.SecurityIdentifier.Value, $ace.AccessMask, [int]$ace.AceFlags
    }
}

function Assert-OrientationAcl {
    param(
        [Parameter(Mandatory)][string]$Path,
        [Parameter(Mandatory)][string]$ControllerSid,
        [Parameter(Mandatory)][string]$ServiceSid,
        [Parameter(Mandatory)][ValidateSet('pending','consumed')][string]$Role,
        [switch]$Replica
    )

    $item = Get-Item -LiteralPath $Path -Force -ErrorAction Stop
    if (!$item.PSIsContainer -or ($item.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'ZTF_ACL_DIRECTORY'
    }
    $expectedDirectory = $Role
    if ($item.Name -cne $expectedDirectory) {
        throw 'ZTF_ACL_ROLE_PATH'
    }
    $canonicalRoot = 'C:\Program Files\DSG-MARS-v13-OperatorSigner\orientation'
    if (!$Replica -and $item.FullName -ine (Join-Path $canonicalRoot $Role)) {
        throw 'ZTF_ACL_PRODUCTION_PATH'
    }
    for ($parent = $item.Parent; $null -ne $parent; $parent = $parent.Parent) {
        if ($parent.Attributes -band [IO.FileAttributes]::ReparsePoint) {
            throw 'ZTF_ACL_REPARSE_PARENT'
        }
    }
    $actual = Get-Acl -LiteralPath $item.FullName -ErrorAction Stop
    if (!$actual.AreAccessRulesProtected) {
        throw 'ZTF_ACL_INHERITANCE'
    }
    $admin = [Security.Principal.SecurityIdentifier]::new('S-1-5-32-544')
    if (!$Replica -and $actual.GetOwner([Security.Principal.SecurityIdentifier]) -ne $admin) {
        throw 'ZTF_ACL_OWNER'
    }

    $descriptor = [Security.AccessControl.RawSecurityDescriptor]::new($actual.GetSecurityDescriptorBinaryForm(), 0)
    $expected = [Security.AccessControl.RawSecurityDescriptor]::new(
        (Get-OrientationAclSpec -Role $Role -ControllerSid $ControllerSid -ServiceSid $ServiceSid))
    $wanted = @(Get-OrientationAclTuples $expected.DiscretionaryAcl | Sort-Object)
    $present = @(Get-OrientationAclTuples $descriptor.DiscretionaryAcl | Sort-Object)
    if ($present.Count -ne $wanted.Count -or ($present -join ',') -cne ($wanted -join ',')) {
        throw 'ZTF_ACL_DACL'
    }
    [pscustomobject]@{
        role = $Role
        protected = $true
        verifiedAces = $present.Count
        administrativeOwnerVerified = !$Replica
    }
}
