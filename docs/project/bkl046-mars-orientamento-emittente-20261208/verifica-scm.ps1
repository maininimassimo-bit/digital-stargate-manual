& {
    $ErrorActionPreference = 'Stop'
    if ($env:COMPUTERNAME -ine 'DSG-SHARED') { throw 'Eseguire su DSG-Shared.' }

    $name = 'DSGMarsV13Operator'
    $entry = Get-ItemProperty -LiteralPath "HKLM:\SYSTEM\CurrentControlSet\Services\$name"
    $service = Get-Service -Name $name
    $source = 'O:\BKL046-MARS-v13-Commissioning-Operatore-Candidato-v6-20261206\commissiona-operatore.py'
    $pin = (Get-FileHash -LiteralPath $source).Hash
    $imageHash = (Get-FileHash -InputStream ([IO.MemoryStream]::new(
        [Text.Encoding]::UTF8.GetBytes([string]$entry.ImagePath)))).Hash
    $pinned = [regex]::Matches([string]$entry.ImagePath, '(?i)\b[0-9a-f]{64}\b') | ForEach-Object Value
    $content = [IO.File]::ReadAllText($source)

    if ($pin -notin $pinned -or $entry.Start -ne 4 -or $entry.ServiceSidType -ne 3 -or
        $entry.ObjectName -ine 'NT SERVICE\DSGMarsV13Operator' -or $service.Status -ne 'Stopped' -or
        !$content.Contains('BKL046_MARS_V13_OPERATOR_COMMISSIONING_WITNESS_V1') -or
        $content.Contains('ZTF_ORIENTATION_ACTION_PERMIT_V1')) { throw 'Assetto SCM diverso da quello atteso.' }

    [ordered]@{
        computer                   = $env:COMPUTERNAME
        service                    = $name
        state                      = $service.Status.ToString()
        start                      = 'Disabled'
        restrictedSidConfiguration = $true
        imagePathSha256            = $imageHash.ToLowerInvariant()
        configuredPayloadSha256    = $pin.ToLowerInvariant()
        matchingPayloadRole        = 'OPERATOR_COMMISSIONING'
        orientationPermitProtocol  = $false
        installedPayloadRead       = $false
        privateKeyRead              = $false
        serviceStartRequested      = $false
        pixInsightStarted          = $false
    } | ConvertTo-Json
}
