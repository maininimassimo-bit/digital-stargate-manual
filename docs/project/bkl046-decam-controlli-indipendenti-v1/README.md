# BKL‑046 · Controlli DECam indipendenti per le ali PSF

La ricerca nelle quattro finestre predefinite, in banda r e con esposizione fra 25 e 65 s, ha trovato coppie candidate SCI/DQ InstCal in NGC 1365 e M83. Nei limiti della ricerca, le finestre NGC 253 e NGC 300 hanno restituito zero righe. Le coppie sono state selezionate sui metadati prima di leggere la fotometria. [Archivio NSF NOIRLab](https://astroarchive.noirlab.edu/)

| Campo | Coppie SCI/DQ candidate | Sottoinsieme fissato | CCD comuni SCI/DQ per visita |
| --- | ---: | --- | ---: |
| NGC 1365 | 54 | Tre pose da 55 s, una per data UT del nome di file, programma 2023A‑248307 | 61 |
| M83 | 11 | Tre pose da 45 s della stessa notte, programma 2014A‑0390 | 60 |

Le sei visite hanno tutti e quattro i CCD prefissati, N4, N12, S4 e S12, con geometria coerente fra SCI e DQ. La ricerca e la selezione HDU sono state rigiocate dalle risposte conservate, con risultati byte-identici. Il controllo cromatico richiede ancora l'abbinamento delle stelle Gaia, la verifica DQ e la misura delle ali. Le tre pose M83 hanno la stessa data e vanno trattate come ripetizioni, con l'indipendenza delle coppie stellari da verificare.

Ho acquisito 12 FITS parziali, per 127.690.560 byte complessivi, e riletto le intestazioni SCI e DQ di tutte le coppie. Per ogni visita coincidono l'identità di esposizione, il filtro, la versione di pipeline e la geometria dei quattro CCD. Una seconda lettura dai file su H: ha riprodotto il manifest con le stesse impronte.

| Riscontro | SHA-256 |
| --- | --- |
| Ricerca | 9a37de1d31da4db85fccbd216a94fb48897d3e21f8f38c6b2dd2a28f14ebf3ab |
| Piano HDU | b79690a6bd8dd0b4bb866884283bb2deb00fcae9d2cf32cbb6b290f89df11fc3 |
| Archivio metadati su H | a9ae230ca5478f30762cf7560acf68b368302c8c39bc2cd9d19e06ca5a4d9e3b |
| Manifest di acquisizione FITS | 95ac803ca984ea42d420e1dadf9475bc6199c393c9c20e026ef64e295cfbe9c9 |

Lo stato documenta gli ingressi fisici per il controllo. La fotometria, la validazione scientifica e l'ammissione PixInsight restano aperte.
