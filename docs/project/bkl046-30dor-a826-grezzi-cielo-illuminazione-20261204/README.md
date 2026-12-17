# 30 Dor A826 — ingressi cielo e illuminazione e verifica del doppietto OH

Il log ESO individua una sola posa cielo di 300 s, MUSE.2014-08-19T08:39:12.569, in modo WFM-NOAO-E. Individua anche una sola posa lampada di 0,4 s, MUSE.2014-08-19T08:37:32.156, usata sia per la posa cielo sia per le quattro pose scientifiche. Il log registra per la lampada il ruolo ILLUM. L’header del grezzo identifica FLAT,LAMP,ILLUM e modo WFM-NOAO-N. I due FITS completi, 255 110 400 e 617 267 520 byte, sono archiviati su H: e verificati per identificativo, dimensioni, SHA-256 e geometria dei 24 rivelatori. La posa cielo contiene anche tre estensioni SGS.

La riduzione scientifica ha applicato subtract-model e cita gli stessi due prodotti intermedi SKY_LINES e SKY_CONTINUUM, derivati dalla posa cielo, per tutte e quattro le pose. Il catalogo statico d’ingresso contiene due righe OH a 6568,774 e 6568,786 Å in aria. Entrambe sono entro 0,064 Å dal centro del canale A826 anche se si ammette l’ampiezza della correzione baricentrica con entrambi i segni. La separazione è piccola rispetto al passo spettrale di 1,25 Å. Le due righe rappresentano il 29,78% del flusso di catalogo nella finestra di ±6 Å. Questa percentuale descrive il catalogo.

Nel grezzo cielo, sulla parte centrale dei rivelatori IFU 01 e 24, è stata usata la calibrazione di traccia e lunghezza d’onda per misurare il canale prefissato. La statistica per slice è la mediana nel nucleo a ±0,625 Å meno la media delle mediane delle due bande laterali, con esclusione dei campioni segnalati come saturi o zero.

| IFU | Slice con eccesso positivo | Mediana dell’eccesso grezzo | Mediane dei controlli a −8, −4, +4, +8 Å |
|---|---:|---:|---:|
| 01 | 48/48 | 332,0 ADU | −5,0, −56,5, −42,25, +8,5 ADU |
| 24 | 48/48 | 372,875 ADU | −4,625, −66,75, −40,75, +8,5 ADU |

Il segnale grezzo è presente in entrambi gli IFU. Le misure sono in ADU, prima della sottrazione di bias, del flat e della riduzione del cielo. Il risultato rende verificabile l’ipotesi di un contributo del cielo al residuo. Restano da misurare il modello sottratto in ciascuna posa e il residuo in flusso calibrato. Le repliche dei tre riscontri coincidono byte per byte. I FITS originali restano sullo storage fisico.

[Flusso ESO di riduzione delle pose cielo](https://www.eso.org/observing/dfo/quality/MUSE/pipeline/pipe_reduc.html)
