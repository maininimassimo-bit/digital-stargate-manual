$ErrorActionPreference = 'Stop'
if ($env:COMPUTERNAME -ine 'DSG-SHARED' -or $PSVersionTable.PSVersion.Major -ne 5) {
    throw 'Usare Windows PowerShell 5 in DSG-Shared.'
}
$base = 'O:\BKL046-MARS-ZTF-V9-Sonda-Collaudo-SCM-20261207'
$runtime = 'C:\Program Files\DSG-MARS-v12-Signer'
$expected = [ordered]@{
    (Join-Path $base 'Collauda-SCM-Sonda.ps1') = '09C326B4FD70678759C665BA8CA82C08D9E748474B0CEF7D460FFD2C5D71CF8D'
    (Join-Path $base 'dist-pins.json') = 'A3B7D79AFE519066EF99882F484CF9B1043A1CB4186F4F3EF03F8B4D42038B15'
    (Join-Path $runtime 'service_scm.py') = '853655965770C2C0FF58975BB31226D3B1488F8A89C1649AE793FF4A5B823332'
    (Join-Path $runtime 'python\python.exe') = 'C42D93504AF87179011BDF7CBD81A1FD1E834CE8DF36E49E34F12148E32C368D'
}
function Verifica-File([string]$Path, [string]$Digest) {
    $file = Get-Item -LiteralPath $Path
    if ($file.PSIsContainer -or ($file.Attributes -band [IO.FileAttributes]::ReparsePoint) -or
        (Get-FileHash -LiteralPath $Path -Algorithm SHA256).Hash -cne $Digest) {
        throw ('File difforme: {0}' -f $file.Name)
    }
}
foreach ($p in $expected.Keys) {
    Verifica-File $p $expected[$p]
}
$manifestBytes = [IO.File]::ReadAllBytes((Join-Path $base 'dist-pins.json'))
$originalMembers = @([Text.Encoding]::UTF8.GetString($manifestBytes) | ConvertFrom-Json)
$originalNested = $originalMembers.Count -eq 1 -and $originalMembers[0] -is [array] -and
    $originalMembers[0].Count -gt 1
$decoded = ConvertFrom-Json -InputObject ([Text.Encoding]::UTF8.GetString($manifestBytes))
$members = @($decoded)
if (-not $originalNested -or $members.Count -ne 13) { throw 'Unexpected manifest shape.' }
$seen = @{}
foreach ($member in $members) {
    if ($member.name -cnotmatch '^[a-zA-Z0-9_-]+\.(py|cs)$' -or $seen.ContainsKey($member.name)) {
        throw 'Nome difforme nel manifest.'
    }
    $seen[$member.name] = $true
    Verifica-File (Join-Path $base $member.name) $member.hash
}
$tokens = $errors = $null
$source = Join-Path $base 'Collauda-SCM-Sonda.ps1'
$null = [System.Management.Automation.Language.Parser]::ParseFile($source,[ref]$tokens,[ref]$errors)
if ($errors.Count -ne 0) { throw 'Syntax error in the original wrapper.' }
$type = Add-Type -TypeDefinition ([IO.File]::ReadAllText((Join-Path $base 'ScmLab.cs'))) -PassThru
if (-not $type.GetMethod('Register') -or -not $type.GetMethod('Start')) {
    throw 'SCM probe entry points are missing.'
}
$arguments = @('-I','-S','-B','-c', 'import ast,pathlib,sys; [ast.parse(pathlib.Path(f).read_bytes(), filename=f) for f in sys.argv[1:]]')
$arguments += @($members | Where-Object name -Like '*.py' | ForEach-Object {Join-Path $base $_.name})
$arguments += Join-Path $runtime 'service_scm.py'
$python = Join-Path $runtime 'python\python.exe'
& $python @arguments
if ($LASTEXITCODE -ne 0) { throw 'Probe Python sources do not parse.' }

$readback = 'O:\BKL046-MARS-ZTF-V9-Rilettura-Collaudo-SCM-20261207\verifica-scm.py'
$state = & $python -I -S -B $readback
if ($LASTEXITCODE -ne 0) { throw 'Read-only SCM state query failed.' }
[ordered]@{
    schema = 'BKL046_SCM_WITNESS_ARTIFACT_READINESS_V1'
    windowsPowerShell = $PSVersionTable.PSVersion.ToString()
    pinnedInputs = $expected.Count
    pinnedMembers = $members.Count
    originalWindowsPowerShellManifestNested = $originalNested
    sourceSyntaxVerified = $true
    csharpRegistrationEntrypointCompiled = $true
    serviceRegistrationCalled = $false
    elevatedExchangeTested = $false
    ordinaryReadback = $state | ConvertFrom-Json
} | ConvertTo-Json -Depth 4