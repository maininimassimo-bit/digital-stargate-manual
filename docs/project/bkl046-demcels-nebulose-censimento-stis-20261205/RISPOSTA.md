# Effetto della miscela Hα e [N II] sul confronto DeMCELS

I pesi relativi dividono la trasmissione N662 per la risposta STIS G750M/6581 del PHOTTAB riportato nei FITS, con la trasmissione di apertura 50CCD di APERTAB. Le due curve nominali N662 concordano nell'intervallo in esame. Le tabelle riportano 150, 250 e 400 km/s con due convenzioni di lunghezza d'onda per N662. I fit usano 250 km/s come scenario, senza attribuire una velocità misurata agli oggetti. La risposta completa di DECam e atmosfera e la correzione STIS dipendente dall'epoca non sono incluse.

Il confronto conserva lo stesso supporto STIS per Hα e per la miscela. La semilarghezza spettrale è 5,5 Å. I fit mantengono le proiezioni DeMCELS e gli anelli di fondo precedenti e confrontano nucleo e ali tenute fuori.

| Oggetto e tessera | Solo Hα | Miscela pesata N662 | Ali con RMS minore, su 8 |
|---|---:|---:|---:|
| SMP19 · LMC_c32_T15 | 1,57″ | 1,55–1,57″ | 4 |
| SMP19 · LMC_c36_T05 | 2,13–2,15″ | 2,11–2,13″ | 6 |
| SMP30 · LMC_c35_T16 | 1,23″ | 1,11–1,13″ | 2 |

Per SMP19 la miscela sposta il kernel di 0–0,02″. Resta una differenza di oltre mezzo secondo d'arco fra le tessere. Per SMP30 la miscela restringe il kernel di 0,10–0,12″, ma non migliora in modo sistematico le ali. Le larghezze ricavate da un profilo Hα puro possono quindi cambiare quando si includono le righe trasmesse. I dati non consentono di attribuire l'effetto alla sola PSF o di calibrare il flusso.

Due esecuzioni hanno prodotto SHA-256 47b153eb041ec57eba9635cc1280fc8c96589c23f4e6f84bb0bf85f28362cafa.

    python -B pesa-righe.py RADICE_ARCHIVIO nuovo-riscontro.json

- [PHOTTAB STIS G750M citato dai FITS](https://hst-crds.stsci.edu/unchecked_get/references/hst/95118575o_pht.fits)
- [APERTAB STIS per la risposta di apertura](https://hst-crds.stsci.edu/unchecked_get/references/hst/y2r1559to_apt.fits)
- [Dati e filtri DeMCELS](https://datalab.noirlab.edu/data/demcels)
- [Curva N662 usata da KRED](https://raw.githubusercontent.com/kslong/kred/778b8cf133cd39d14e511d53180d4833648cc2d9/data/n662.txt)
