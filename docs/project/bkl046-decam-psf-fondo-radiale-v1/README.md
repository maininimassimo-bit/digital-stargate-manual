# BKL‑046 · Sensibilità delle ali PSF a un fondo radiale

Il controllo usa le stesse sorgenti blu e rosse, le stesse visite, gli stessi pixel SCI/DQ, i centri e le aperture del controllo affine precedente. Aggiunge un termine in r² al fondo affine. Nell'anello di fondo fra 7,5 e 9 arcsec, a turno una delle tre fasce di uguale area viene lasciata fuori. I due modelli usano gli stessi pixel di addestramento per ciascuna fascia. La misura delle ali rimane il rapporto fra il flusso fra 4 e 6 arcsec e quello entro 6 arcsec. La prova sintetica verifica il recupero del termine radiale noto, l'errore di previsione e il rifiuto di un pixel DQ nell'apertura.

| Campo | Contrasti misurabili | Intervalli di sensibilità con segno stabile | Rapporto mediano degli errori radiale/affine nelle tre fasce |
| --- | ---: | ---: | --- |
| Orion | 3 | 1 | 1,002 · 1,003 · 1,009 |
| M20 | 3 | 1 | 1,001 · 0,996 · 0,982 |

In Orion il contrasto negativo della prima posa già stabile con il fondo affine conserva il segno con il fondo radiale. Nella seconda posa il contrasto positivo stabile con il fondo affine perde il segno stabile. In M20 una posa dà un contrasto positivo stabile solo con il nuovo protocollo. Le tre pose M20 riusano la stessa coppia e lo stesso CCD. Il passaggio dal fondo affine al controllo radiale cambia anche la partizione usata per gli intervalli, da quadranti a fasce, mentre i rapporti di errore nella tabella confrontano i due modelli sulle stesse fasce.

Il limite interno dell'anello di fondo è esterno all'apertura. La previsione dentro l'apertura resta un'estrapolazione. Gli intervalli descrivono sensibilità alla procedura di fondo. Restano aperte la dipendenza cromatica, la risposta generalizzabile delle ali e la qualifica del campo intero. Nessuna esecuzione PixInsight e nessuna chiusura scientifica.

Riproduzione su DSG‑Shared con `python -I -S -B misura.py NUOVO_JSON`, usando gli ingressi FITS e il runtime dell'esperimento affine. Il codice e il rapporto affine di partenza sono fissati per SHA‑256 nel programma.

Le due esecuzioni hanno prodotto rapporti byte-identici.

| Riscontro | SHA-256 |
| --- | --- |
| Codice dell'esperimento | 8627f5c17c4bf83f63f859c50fe395756d66947dc26f059cc531ab94b8669dc5 |
| Rapporto e replica | 1e475c3ee027aafcfe8135788709e753dc0cde174b8a2f831ab6fdcd263be0fe |
| Archivio di verifica su H | 03bcc032d6e0bdb4988eaf9b9d59e9e6e16b9ed06f7a5671336038f49c8a8bb2 |
