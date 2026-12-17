[CmdletBinding()]
param(
    [ValidateSet('Inspect','Install')][string]$Mode = 'Inspect'
)
$ErrorActionPreference = 'Stop'
$root = 'C:\Program Files\DSG-MARS-UI-v13'
$staging = 'U:\coordinatore-r4-bkl046\BKL046-MARS-v13-staging-console-20261203\staging'
$inventoryPin = 'dd71cf2e23d3f3fd0b1aa30efdb90379977f6c127cce703b28bdfe28e6242d89'
if ([Environment]::MachineName -ine 'DSG-SHARED') { throw 'MARS_INSTALL_HOST' }
$inventoryPath = Join-Path $staging 'inventory.json'
function Get-Digest([byte[]]$Raw) {
    $sha = [Security.Cryptography.SHA256]::Create()
    try { return [BitConverter]::ToString($sha.ComputeHash($Raw)).Replace('-','').ToLowerInvariant() }
    finally { $sha.Dispose() }
}
$raw = [IO.File]::ReadAllBytes($inventoryPath)
if ((Get-Digest $raw) -cne $inventoryPin) { throw 'MARS_INSTALL_INVENTORY_PIN' }
$inventory = [Text.Encoding]::UTF8.GetString($raw) | ConvertFrom-Json
if ($inventory.schema -cne 'BKL046_MARS_PROTECTED_PROGRAM_V1' -or @($inventory.files).Count -ne 2500) {
    throw 'MARS_INSTALL_INVENTORY_SCOPE'
}
$seen = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
foreach ($entry in $inventory.files) {
    if ($entry.path -cnotmatch '^[a-zA-Z0-9_./@+-]+$' -or
        @($entry.path.Split('/') | Where-Object { $_ -in '', '.', '..' }).Count -ne 0 -or
        !$seen.Add($entry.path)) {
        throw 'MARS_INSTALL_INVENTORY_PATH'
    }
}
$principal = [Security.Principal.WindowsPrincipal]::new([Security.Principal.WindowsIdentity]::GetCurrent())
$admin = $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if ($Mode -eq 'Inspect') {
    [pscustomobject]@{
        inventoryVerified = $true
        files = $seen.Count
        administrativeToken = $admin
        targetExists = Test-Path -LiteralPath $root
        installed = $false
    } | ConvertTo-Json -Compress
    return
}
$canonical = 'K:\DigitalStarGate\pixinsight-coordination-20261114-r1'
$state = (Get-Item -LiteralPath (Join-Path $canonical 'state') -ErrorAction Stop).FullName
$lockPath = Join-Path $state 'host.lock'
$lock = [IO.File]::Open($lockPath,'Open','ReadWrite','None')
try {
    if ((Get-Digest ([IO.File]::ReadAllBytes((Join-Path $canonical 'CURRENT.json')))) -cne 'da446f4272522fd192f6de3dab61fb63b22a0f4f8491772ae4475ca0cb2518dd') {
        throw 'MARS_INSTALL_CANONICAL_PIN'
    }
    if ((Test-Path -LiteralPath (Join-Path $state 'active.json')) -or (Get-Process PixInsight -ErrorAction SilentlyContinue)) {
        throw 'MARS_INSTALL_R4_RETAINED_OR_PIXINSIGHT_PRESENT'
    }
if (!$admin) { throw 'MARS_INSTALL_ADMIN_TOKEN_REQUIRED' }
if ($PSVersionTable.PSEdition -ne 'Desktop') { throw 'MARS_INSTALL_WINDOWS_POWERSHELL_REQUIRED' }
if (Test-Path -LiteralPath $root) { throw 'MARS_INSTALL_TARGET_EXISTS' }
$rights = [Security.AccessControl.DirectorySecurity]::new()
$rights.SetSecurityDescriptorSddlForm('O:BAG:BAD:P(A;OICI;FA;;;BA)(A;OICI;FA;;;SY)(A;OICI;0x1200a9;;;BU)')
$fileRights = [Security.AccessControl.FileSecurity]::new()
$fileRights.SetSecurityDescriptorSddlForm('O:BAG:BAD:P(A;;FA;;;BA)(A;;FA;;;SY)(A;;0x1200a9;;;BU)')
$created = [Collections.Generic.HashSet[string]]::new([StringComparer]::OrdinalIgnoreCase)
$work = Join-Path 'C:\Program Files' ('DSG-MARS-UI-v13-stage-' + [guid]::NewGuid().ToString('N'))
if (Test-Path -LiteralPath $work) { throw 'MARS_INSTALL_UNEXPECTED_DIRECTORY' }
$null = [IO.Directory]::CreateDirectory($work, $rights)
$null = $created.Add($work)
function Publish-Once([string]$Path,[byte[]]$Bytes) {
    $file = [IO.FileStream]::new($Path,[IO.FileMode]::CreateNew,
        [Security.AccessControl.FileSystemRights]::Write,[IO.FileShare]::None,4096,
        [IO.FileOptions]::WriteThrough,$fileRights)
    try { $file.Write($Bytes,0,$Bytes.Length); $file.Flush($true) }
    finally { $file.Dispose() }
}
foreach ($entry in $inventory.files) {
    $from = Join-Path $staging $entry.path
    $to = Join-Path $work $entry.path
    $input = [IO.File]::ReadAllBytes($from)
    if ($input.Length -ne $entry.bytes -or (Get-Digest $input) -cne $entry.sha256) {
        throw ('MARS_INSTALL_SOURCE_PIN ' + $entry.path)
    }
    $parts = $entry.path.Split('/')
    $folder = $work
    for ($i = 0; $i -lt $parts.Length - 1; $i++) {
        $folder = Join-Path $folder $parts[$i]
        if ($created.Add($folder)) {
            if (Test-Path -LiteralPath $folder) { throw 'MARS_INSTALL_UNEXPECTED_DIRECTORY' }
            $null = [IO.Directory]::CreateDirectory($folder,$rights)
        }
    }
    Publish-Once $to $input
    if ((Get-Digest ([IO.File]::ReadAllBytes($to))) -cne $entry.sha256) {
        throw ('MARS_INSTALL_READBACK ' + $entry.path)
    }
}
Publish-Once (Join-Path $work 'inventory.json') $raw
$script = [IO.File]::ReadAllText((Join-Path $work 'verifica-custodia.ps1'))
$staged = (& ([scriptblock]::Create($script)) -Root $work -Mode Staging) | ConvertFrom-Json
if (!$staged.protectionVerified -or $staged.files -ne ($seen.Count + 1)) {
    throw 'MARS_INSTALL_INCOMPLETE'
}
[IO.Directory]::Move($work,$root)
$check = & ([scriptblock]::Create($script)) -Root $root
[pscustomobject]@{
    installed = $true
    inventorySha256 = $inventoryPin
    custody = $check | ConvertFrom-Json
} | ConvertTo-Json -Depth 4 -Compress

} finally { $lock.Dispose() }
