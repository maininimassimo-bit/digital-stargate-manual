# BKL-046 · Confronto centrale SkyMapper e DECam in banda r

I cinque ritagli SkyMapper DR4, con le maschere associate, sono stati proiettati sulla stessa griglia TAN delle quattro pose DECam per campo. La selezione richiede quattro pixel finiti e privi di flag per ciascuna interpolazione. L'esclusione Gaia a 6 arcsec si applica a tutte le epoche. Le mediane sono calcolate su tessere 5 × 5 della griglia con almeno otto campioni comuni. [SkyMapper DR4](https://skymapper.anu.edu.au/data-release/dr4/)

| Campo | Punti dopo esclusione Gaia | Tessere | Spearman tra strumenti | Dopo sottrazione di un piano, esplorativo |
| --- | ---: | ---: | ---: | ---: |
| Orion | 413 | 16 | −0,900 a −0,821 | +0,500 a +0,703 |
| M20 | 323 | 16 | +0,994 a +1,000 | +0,882 a +0,935 |

Il segno opposto in Orion si ripete sulle due epoche SkyMapper e sulle quattro esposizioni DECam. Dopo aver sottratto un piano stimato separatamente per ogni posa sulle stesse tessere, i residui in Orion risultano concordi. Il piano descrive l'86,8–87,4% della varianza delle mediane SkyMapper e il 97,8–98,0% di quella DECam in Orion. La verifica del confronto prima della sottrazione del piano ha riprodotto le stesse correlazioni. La rimozione del piano è stata introdotta dopo l'osservazione del segno opposto e resta esplorativa.

Questi ranghi misurano morfologia relativa su un ritaglio centrale. Restano da qualificare la trasmissione di banda, il confronto a PSF compatibile, l'incertezza e il fondo sul campo intero. I risultati non attribuiscono la pendenza a una causa strumentale o astronomica. Nessuna chiusura scientifica e nessun nuovo avvio PixInsight.

- Archivio degli ingressi SkyMapper sullo storage H, SHA-256 `197c24b5ae8afeea52a5a3979170f891bb70fb48106aaa0aaf991149edfc7347`
- Archivio del confronto sullo storage H, SHA-256 `2f693b4f10f7a77003ccbf9873764403c2fe5baabfbccb9442f974e0017c67b5`
- Riscontro diagnostico, SHA-256 `c39ad9cf7d854c439bceab8dcefae954894fe04ccd1a179f87fafbae4c28ac56`
