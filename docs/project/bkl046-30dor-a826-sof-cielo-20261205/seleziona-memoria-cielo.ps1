function Select-DsgSkyMemory {
    param(
        [Parameter(Mandatory)][long]$AvailableBytes,
        [Parameter(Mandatory)][long]$CommitLimit,
        [Parameter(Mandatory)][long]$CommittedBytes
    )
    if ($AvailableBytes -lt 0 -or $CommittedBytes -lt 0 -or $CommitLimit -le 0) {
        throw 'Dati memoria Windows non validi.'
    }
    $commitFree = $CommitLimit - $CommittedBytes
    $physicalMargin = 1GB
    $commitMargin = 1536MB
    foreach ($candidate in 7680, 6656, 6144, 5632, 5120, 4608) {
        if ($AvailableBytes -ge $candidate * 1MB + $physicalMargin -and
            $commitFree -ge $candidate * 1MB + $commitMargin) {
            return [pscustomobject]@{
                GuestMiB = $candidate
                AvailableBytes = $AvailableBytes
                CommitFreeBytes = $commitFree
                PhysicalMarginBytes = $physicalMargin
                CommitMarginBytes = $commitMargin
            }
        }
    }
    throw "Margine insufficiente per avviare il guest del cielo. RAM disponibile $AvailableBytes byte, commit disponibile $commitFree byte."
}