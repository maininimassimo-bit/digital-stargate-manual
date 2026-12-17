# BKL-046 · UVIS F814W, scala nominale della semiampiezza

Il controllo usa gli otto FLC e i [rapporti prospettici](BKL-046-UVIS-F814W-NGC3510-4565-CONFERMA-v1.md) di NGC 3510 e NGC 4565. Gli otto file sono stati riletti su H e coincidono con le impronte di acquisizione. PHOTCORR e FLUXCORR sono COMPLETE, BUNIT è ELECTRONS e PHOTFLAM è uguale sui due chip di ogni esposizione. Nelle quattro coppie, il rapporto di PHOTFLAM fra posa appaiata e riferimento differisce da uno al massimo di 1,33 × 10⁻⁷. [Calibrazione UVIS STScI](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps#id-3.2UVISDataCalibrationSteps-3.2.13FluxnormalizationforUVIS1andUVIS2)

La semiampiezza mediana del modello NGC 2808 in elettroni è divisa per EXPTIME e moltiplicata per PHOTFLAM della prima posa di ciascuna visita. La scala equivalente riguarda l'operatore corrente di apertura compensata sul rivelatore. I valori sono espressi in erg cm⁻² s⁻¹ Å⁻¹.

| Raggio | Intervallo delle semiampiezze mediane nelle quattro visite |
| --- | ---: |
| 3 px | 2,63–4,60 × 10⁻²⁰ |
| 5 px | 5,34–9,30 × 10⁻²⁰ |
| 9 px | 1,15–1,99 × 10⁻¹⁹ |

Se l'applicazione richiedesse una semiampiezza mediana entro il 5% del segnale differenziale, a 5 px le scale misurate corrisponderebbero a segnali equivalenti di almeno 1,07–1,86 × 10⁻¹⁸ nelle quattro visite. Il 5% è uno scenario diagnostico. Il vecchio limite di due unità dei controlli gaussiani appartiene al coefficiente sintetico di quel protocollo e richiede un collegamento fisico prima di essere applicabile qui.

Il rapporto non applica la mappa di area dei pixel o la correzione d'apertura e non include l'incertezza sistematica di calibrazione. La qualifica del flusso fisico richiede un operatore coerente con la misura, il relativo modello d'errore e un budget motivato dal segnale scientifico. NOISE_FLUX/3 resta aperto. Zero prove native e zero chiusure scientifiche. [Fotometria UVIS STScI](https://hst-docs.stsci.edu/wfc3dhb/chapter-9-wfc3-data-analysis/9-1-photometry)

| Artefatto | SHA-256 |
| --- | --- |
| Fascicolo su H | c264443cdb50cf15b1a068ac84084b15fb2da53bba765e4eb0c69bdbfc4f4e2e |
| Rapporto, riprodotto byte per byte | 67341370b73bc06fa5d15ebaae3d207d6a03d75f8a935e3ec9a74920e1dd09d8 |
| Protocollo | 40a8f18a06308e17f13cb3ed47f69475220f3ac99bbc2351d71c86e52937bb9d |
