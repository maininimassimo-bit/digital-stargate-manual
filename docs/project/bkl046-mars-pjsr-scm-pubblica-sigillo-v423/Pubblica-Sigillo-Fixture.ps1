[CmdletBinding()]
param([ValidateSet('Fixture')][string]$Mode = 'Fixture')

$ErrorActionPreference = 'Stop'
$root = 'O:\BKL046-MARS-PJSR-SCM-pubblica-sigillo-v423'
$active = '8928901db1f608b24d46a610f5707625073d586c0977b2129ccfc5321fe64a5a'
$activePath = 'K:\DigitalStarGate\pixinsight-coordination-20261114-r1\state\active.json'
$hex = '^[a-f0-9]{64}$'

function Digest([byte[]]$Raw) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { [BitConverter]::ToString($sha.ComputeHash($Raw)).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
}

function Descriptor($Acl) {
    $parsed = [Security.AccessControl.RawSecurityDescriptor]::new($Acl.GetSecurityDescriptorBinaryForm(),0)
    if (!$parsed.DiscretionaryAcl) { throw 'PJSR_SEAL_PUBLISH_NULL_DACL' }
    $entries = @(foreach ($rule in $parsed.DiscretionaryAcl) {
        '{0}|{1}|{2}|{3}' -f $rule.SecurityIdentifier.Value,([int]$rule.AceType),([int]$rule.AceFlags),$rule.AccessMask
    })
    '{0}|{1}|{2}' -f $parsed.Owner.Value,$Acl.AreAccessRulesProtected,((@($entries)|Sort-Object)-join ';')
}

function Ordinary([string]$Path, [bool]$Directory) {
    $entry = Get-Item -LiteralPath $Path -Force
    if ([bool]$entry.PSIsContainer -ne $Directory -or ($entry.Attributes -band [IO.FileAttributes]::ReparsePoint)) {
        throw 'PJSR_SEAL_PUBLISH_OBJECT'
    }
    $entry
}

function Confirm-Acl([string]$Path, $Expected) {
    if ((Descriptor (Get-Acl -LiteralPath $Path)) -cne (Descriptor $Expected)) {
        throw 'PJSR_SEAL_PUBLISH_ACL'
    }
}

function New-FlushFile([string]$Path, [byte[]]$Raw, $Acl) {
    $stream = [IO.FileStream]::new($Path,[IO.FileMode]::CreateNew,[Security.AccessControl.FileSystemRights]::Write,
        [IO.FileShare]::None,65536,[IO.FileOptions]::WriteThrough,$Acl)
    try { $stream.Write($Raw,0,$Raw.Length); $stream.Flush($true) }
    finally { $stream.Dispose() }
}

function Confirm-Publication([string]$Destination, [string]$BundlePin, [string]$MetadataPin, $DirAcl, $FileAcl) {
    $null = Ordinary $Destination $true
    Confirm-Acl $Destination $DirAcl
    $members = @(Get-ChildItem -LiteralPath $Destination -Force | Select-Object -ExpandProperty Name | Sort-Object)
    if (($members -join ',') -cne 'bootstrap.dpapi.json,seal.json') {
        throw 'PJSR_SEAL_PUBLISH_INCOMPLETE'
    }
    foreach ($item in @(@('bootstrap.dpapi.json',$BundlePin),@('seal.json',$MetadataPin))) {
        $leaf = Ordinary (Join-Path $Destination $item[0]) $false
        if ($leaf.Length -lt 1 -or $leaf.Length -gt 50000 -or
            (Get-FileHash -LiteralPath $leaf.FullName).Hash -ine $item[1]) {
            throw 'PJSR_SEAL_PUBLISH_CONTENT'
        }
        Confirm-Acl $leaf.FullName $FileAcl
    }
}

function Publish-Custody([string]$Control, [byte[]]$Bundle, $Proof, $DirAcl, $FileAcl) {
    $null = Ordinary $Control $true
    if ($Bundle.Length -lt 1 -or $Bundle.Length -gt 50000 -or $Proof.bundleSha256 -cnotmatch $hex -or
        $Proof.publicSha256 -cnotmatch $hex -or $Proof.receiptSha256 -cnotmatch $hex -or
        (Digest $Bundle) -cne $Proof.bundleSha256) {
        throw 'PJSR_SEAL_PUBLISH_PROOF'
    }
    $parsed = [Text.UTF8Encoding]::new($false,$true).GetString($Bundle) | ConvertFrom-Json
    if ($parsed.schema -cne 'BKL046_MARS_PJSR_BOOTSTRAP_KEY_V1' -or
        $parsed.publicSha256 -cne $Proof.publicSha256) { throw 'PJSR_SEAL_PUBLISH_PUBLIC_PIN' }
    $metadata = [ordered]@{
        schema = 'BKL046_MARS_PJSR_SEALED_PUBLICATION_V1'
        bundleSha256 = $Proof.bundleSha256
        publicSha256 = $Proof.publicSha256
        receiptSha256 = $Proof.receiptSha256
    }
    $footer = [Text.UTF8Encoding]::new($false).GetBytes(($metadata | ConvertTo-Json -Compress))
    $metadataPin = Digest $footer
    $final = Join-Path $Control 'sealed-material'
    if (Test-Path -LiteralPath $final) {
        Confirm-Publication $final $Proof.bundleSha256 $metadataPin $DirAcl $FileAcl
        return $false
    }
    $stage = Join-Path $Control ('sealed-stage-' + [guid]::NewGuid().ToString('N'))
    if (Test-Path -LiteralPath $stage) { throw 'PJSR_SEAL_PUBLISH_STAGE_EXISTS' }
    $null = [IO.Directory]::CreateDirectory($stage,$DirAcl)
    Confirm-Acl $stage $DirAcl
    New-FlushFile (Join-Path $stage 'bootstrap.dpapi.json') $Bundle $FileAcl
    New-FlushFile (Join-Path $stage 'seal.json') $footer $FileAcl
    Confirm-Publication $stage $Proof.bundleSha256 $metadataPin $DirAcl $FileAcl
    [IO.Directory]::Move($stage,$final)
    Confirm-Publication $final $Proof.bundleSha256 $metadataPin $DirAcl $FileAcl
    $true
}

function Expect-Error([scriptblock]$Test, [string]$Expected) {
    try { $null = & $Test; throw 'PJSR_SEAL_FIXTURE_ACCEPTED' }
    catch { if ($_.Exception.Message -cne $Expected) { throw } }
}

if ([Environment]::MachineName -ine 'DSG-SHARED' -or $PSVersionTable.PSEdition -cne 'Desktop') {
    throw 'PJSR_SEAL_PUBLISH_FIXTURE_SCOPE'
}
if ((Get-FileHash -LiteralPath $activePath).Hash -ine $active) { throw 'PJSR_SEAL_PUBLISH_R4' }
$null = Ordinary $root $true
$fixture = Join-Path $root ('seal-fixture-' + [guid]::NewGuid().ToString('N'))
$null = New-Item -ItemType Directory -Path $fixture
$sid = [Security.Principal.WindowsIdentity]::GetCurrent().User.Value
$dirAcl = [Security.AccessControl.DirectorySecurity]::new()
$dirAcl.SetSecurityDescriptorSddlForm("O:${sid}G:${sid}D:P(A;OICI;FA;;;${sid})(A;OICI;FA;;;SY)")
$fileAcl = [Security.AccessControl.FileSecurity]::new()
$fileAcl.SetSecurityDescriptorSddlForm("O:${sid}G:${sid}D:P(A;;FA;;;${sid})(A;;FA;;;SY)")
try {
    $fake = [ordered]@{schema='BKL046_MARS_PJSR_BOOTSTRAP_KEY_V1';publicSha256=('a'*64);fixture='synthetic'}
    $bundle = [Text.UTF8Encoding]::new($false).GetBytes(($fake | ConvertTo-Json -Compress))
    $proof = [pscustomobject]@{bundleSha256=(Digest $bundle);publicSha256=('a'*64);receiptSha256=('b'*64)}
    $wrong = [pscustomobject]@{bundleSha256=('0'*64);publicSha256=('a'*64);receiptSha256=('b'*64)}
    Expect-Error { Publish-Custody $fixture $bundle $wrong $dirAcl $fileAcl } 'PJSR_SEAL_PUBLISH_PROOF'
    $abandoned = Join-Path $fixture ('sealed-stage-' + [guid]::NewGuid().ToString('N'))
    $null = [IO.Directory]::CreateDirectory($abandoned,$dirAcl)
    New-FlushFile (Join-Path $abandoned 'bootstrap.dpapi.json') $bundle $fileAcl
    $final = Join-Path $fixture 'sealed-material'
    if (Test-Path -LiteralPath $final) { throw 'PJSR_SEAL_FIXTURE_EARLY_PUBLICATION' }
    if ((Publish-Custody $fixture $bundle $proof $dirAcl $fileAcl) -cne $true) {
        throw 'PJSR_SEAL_FIXTURE_MISSING_PUBLICATION'
    }
    if ((Publish-Custody $fixture $bundle $proof $dirAcl $fileAcl) -cne $false) {
        throw 'PJSR_SEAL_FIXTURE_DUPLICATE'
    }
    $other = [pscustomobject]@{bundleSha256=$proof.bundleSha256;publicSha256=$proof.publicSha256;receiptSha256=('c'*64)}
    Expect-Error { Publish-Custody $fixture $bundle $other $dirAcl $fileAcl } 'PJSR_SEAL_PUBLISH_CONTENT'
    if (!(Test-Path -LiteralPath (Join-Path $abandoned 'bootstrap.dpapi.json'))) { throw 'PJSR_SEAL_FIXTURE_STAGE' }
    if ((Get-FileHash -LiteralPath $activePath).Hash -ine $active) { throw 'PJSR_SEAL_PUBLISH_R4' }
} finally {
    # All entries were created in this uniquely named fixture.
    foreach ($child in @(Get-ChildItem -LiteralPath $fixture -Directory -Force)) {
        if ($child.Name -cnotmatch '^(sealed-material|sealed-stage-[a-f0-9]{32})$' -or
            ($child.Attributes -band [IO.FileAttributes]::ReparsePoint)) { throw 'PJSR_SEAL_FIXTURE_CLEANUP_SCOPE' }
        foreach ($leafName in 'bootstrap.dpapi.json','seal.json') {
            $leaf = Join-Path $child.FullName $leafName
            if (Test-Path -LiteralPath $leaf) { [IO.File]::Delete($leaf) }
        }
        [IO.Directory]::Delete($child.FullName,$false)
    }
    [IO.Directory]::Delete($fixture,$false)
}
[ordered]@{mode='Fixture';ntfsPublication=$true;aclReadback=$true;unpublishedStageIgnored=$true;
    exactRereadDidNotRewrite=$true;differentReceiptRejected=$true;badBundlePinRejected=$true;
    installedServiceTested=$false;productionBundlePublished=$false;canonicalWritten=$false;
    pixInsightStarted=$false} | ConvertTo-Json -Compress
