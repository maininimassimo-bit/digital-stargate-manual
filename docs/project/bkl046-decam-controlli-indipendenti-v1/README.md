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

## Verifica fotometrica offline

Ho fissato le coppie Gaia prima di misurare i pixel, applicando la proiezione all'epoca di ogni posa, l'isolamento di 18 arcsec e l'abbinamento entro 0,30 magnitudini G sullo stesso CCD in tutte e tre le visite. Risultano 11 coppie disgiunte su tre CCD in NGC 1365 e quattro coppie disgiunte su tre CCD in M83. I dati Gaia DR3 (ESA/Gaia/DPAC) provengono dal servizio TAP di Heidelberg. [Gaia DR3 a Heidelberg](https://gaia.ari.uni-heidelberg.de/)

| Campo e modello | Contrasti misurabili | Occorrenze con segno stabile | Coppie con lo stesso segno stabile in tutte e tre le pose |
| --- | ---: | ---: | ---: |
| NGC 1365, fondo costante | 26/33 | 3 | 1 |
| NGC 1365, fondo affine | 26/33 | 14 | 1 |
| NGC 1365, fondo radiale | 20/33 | 1 | 0 |
| M83, ciascuno dei tre modelli | 0/12 | 0 | 0 |

In NGC 1365 la stessa coppia sul CCD S4 conserva un contrasto positivo con fondo costante e affine nelle tre pose. Nessuna coppia conserva un segno stabile nelle tre pose con fondo radiale. In M83 tutte le 24 misure stellari candidate sono state respinte dal criterio S/N del nucleo già fissato, prima della misura delle ali. L'esito riguarda i campioni selezionati. Restano aperti il contrasto cromatico generalizzabile e la validazione della PSF sull'intero campo.

Il primo adattamento del codice si fermava su un profilo interno respinto pur con una larghezza misurata. La versione riprodotta registra il motivo del rifiuto e applica gli stessi criteri e le stesse coppie già fissate. I due rapporti fotometrici sono identici byte per byte. PixInsight è rimasto chiuso.

| Riscontro | SHA-256 |
| --- | --- |
| Cataloghi Gaia e impronte delle interrogazioni | ac8f3ece191c1c6b4b7a7b3f5a44b74297cd1b80a816325cde1de52fa30d8245 |
| Coppie fissate prima della fotometria | 6fbe70add204ae59227ff40582a84be48b3d583bed6be35339dcbeba5e7e2853 |
| Rapporto fotometrico e replica | 0eb01d4828ae9b255c8c3e96c18e4b1cceb431cddbfaa30dea16ae877c96c176 |
| Archivio fotometrico su H | 50101ffe1a3f7d9a93effcacb55617ea9f79bc9d15c6830525b67283bf439828 |

## Confronto a fasce uguali

Il controllo ricalcola il fondo affine e quello radiale sulle stesse tre fasce dell'anello, lasciando fuori a turno una fascia. Usa le coppie già fissate, le stesse maschere, gli stessi centri di apertura e lo stesso criterio S/N. Le misure fotometriche precedenti sono state ricalcolate e confrontate per ogni stella prima di aggiungere il nuovo risultato.

In NGC 1365, il fondo affine mantiene 26 contrasti misurabili e dà 16 occorrenze con segno stabile. Con fondo radiale risultano 20 contrasti misurabili e una sola occorrenza con segno stabile. Su 20 occorrenze nominalmente misurabili con entrambi i modelli, otto hanno un intervallo completo con entrambi. Solo una di queste conserva lo stesso segno stabile nei due modelli.

La coppia S4 che dava un contrasto positivo stabile nelle tre pose con fondo affine e quadranti mantiene il segno positivo nelle prime due pose con fondo affine e fasce. Nella terza, l'intervallo comprende zero. Nessuna coppia conserva un segno stabile in tutte e tre le pose con la partizione a fasce, sia con il modello affine sia con quello radiale. In M83 restano zero contrasti misurabili.

Il confronto indica che anche la partizione del fondo incide sulla stabilità del segno. Gli intervalli descrivono la sensibilità in questo campione. Le due repliche sono byte-identiche e non ci sono nuove chiusure scientifiche.

| Riscontro | SHA-256 |
| --- | --- |
| Codice di confronto | 909dd11c66640427c0048f89a365d79d07f475fa0a7adbba74fc79bf26fcb63a |
| Rapporto e replica | 283ee2a8a038b940128c6f5c74352edf8f6c7687b95c42a2da8ea24413673b86 |
| Archivio del confronto su H | 614ab6079209d2cbbaa239be7bd0512f087ed116d9cdf12642ac56dbcb708195 |
