Set-StrictMode -Version 2
function Get-ZtfProtectedAllowAcl([string]$Sddl){
    $descriptor=[Security.AccessControl.RawSecurityDescriptor]::new($Sddl)
    $flags=[Security.AccessControl.ControlFlags]
    if(!$descriptor.Owner -or !$descriptor.DiscretionaryAcl -or
       !($descriptor.ControlFlags -band $flags::DiscretionaryAclProtected) -or
       !($descriptor.ControlFlags -band $flags::DiscretionaryAclPresent)){
        throw 'ZTF_ACL_PROTECTED_DESCRIPTOR'
    }
    $entries=[Collections.Generic.List[string]]::new()
    for($i=0;$i -lt $descriptor.DiscretionaryAcl.Count;$i++){
        $ace=$descriptor.DiscretionaryAcl.get_Item($i)
        if($ace -isnot [Security.AccessControl.CommonAce] -or
           $ace.AceType -ne [Security.AccessControl.AceType]::AccessAllowed -or
           (([int]$ace.AceFlags) -band 16)){
            throw 'ZTF_ACL_EXPLICIT_ALLOW_ONLY'
        }
        $bytes=[byte[]]::new($ace.BinaryLength)
        $ace.GetBinaryForm($bytes,0)
        $entries.Add([Convert]::ToBase64String($bytes))
    }
    $entries.Sort([StringComparer]::Ordinal)
    $descriptor.Owner.Value+'|'+[int]$descriptor.ControlFlags+'|'+($entries -join '|')
}
function Compare-ZtfProtectedAllowAcl([string]$Actual,[string]$Expected){
    (Get-ZtfProtectedAllowAcl $Actual) -ceq (Get-ZtfProtectedAllowAcl $Expected)
}
