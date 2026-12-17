Set-StrictMode -Version 2
function Get-ZtfReplicaObject([string]$Path,[bool]$Directory){
    $identity=[DsgZtfReplicaObject]::Inspect($Path,$Directory)
    $acl=Get-Acl -LiteralPath $Path
    $sections=[Security.AccessControl.AccessControlSections]::Owner -bor [Security.AccessControl.AccessControlSections]::Access
    $security=$acl.GetSecurityDescriptorSddlForm($sections)
    if([DsgZtfReplicaObject]::Inspect($Path,$Directory) -cne $identity){throw 'ZTF_OBJECT_IDENTITY_DRIFT'}
    [pscustomobject]@{path=$Path;directory=$Directory;identity=$identity;security=$security}
}
function Remove-ZtfReplicaObject([string]$Root,$Known){
    $rootPath=[IO.Path]::GetFullPath($Root).TrimEnd('\')
    $full=[IO.Path]::GetFullPath($Known.path)
    if(!$full.StartsWith($rootPath+'\',[StringComparison]::OrdinalIgnoreCase)){throw 'ZTF_OBJECT_OUTSIDE_ROOT'}
    $current=Get-ZtfReplicaObject $full ([bool]$Known.directory)
    if($current.identity -cne $Known.identity){throw 'ZTF_OBJECT_IDENTITY_DRIFT'}
    if($current.security -cne $Known.security){throw 'ZTF_OBJECT_SECURITY_DRIFT'}
    [DsgZtfReplicaObject]::Remove($full,[bool]$Known.directory,$Known.identity)
    if(Test-Path -LiteralPath $full){throw 'ZTF_OBJECT_REMOVAL_UNCONFIRMED'}
}
