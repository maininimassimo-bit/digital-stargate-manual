# BKL‑046 · Controllo fotometrico indipendente F660N sul CCD ACS in Orione

Gli otto FLC MAST per le visite 02 e 06 confermano 757 aperture candidate con lo stesso CCD fisico, almeno 2.000 pixel di spostamento X e WCS completa. La maschera comune a tutti gli otto file raggiunge al massimo il 58,41% per apertura. Nessuna apertura supera la soglia dell'80%. Nessuna supera la soglia neppure nelle quattro combinazioni tra bande con un solo FLC per banda e visita.

Il controllo supplementare mantiene l'80% e costruisce la maschera comune separatamente per ogni coppia appaiata per durata. Con sfocatura aggiunta da 1″ si ottiene:

| Banda | Durata | Aperture | Rapporto visita 06/02 mediano | P05–P95 |
|---|---:|---:|---:|---:|
| F658N | 1001 s | 36 | 1,010 | 0,994–1,022 |
| F658N | 1078 s | 30 | 1,007 | 0,996–1,022 |
| F660N | 1501 s | 6 | 1,469 | 0,891–2,330 |
| F660N | 1578 s | 7 | 0,942 | 0,708–1,739 |

Le due coppie F660N non condividono aperture alla soglia fissata. Sono osservate variazioni F660N più ampie di quelle F658N nei rispettivi supporti. Il controllo non identifica un effetto di banda sul medesimo campione né una variazione della passabanda locale. I percentili sono descrittivi e i pochissimi punti F660N non sostengono una generalizzazione. [Selezione geometrica e sorgenti MAST](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/526d7df1b870ec43908a5f917c28463a674664e2)

Gli otto FLC integrali sono archiviati su H: con impronta individuale. Il pacchetto di calcolo e il suo riscontro, incluso il fallimento del controllo principale, sono conservati su H: e K:. Si può ripetere il calcolo indicando al verificatore il file di output e la directory dei FITS come secondo argomento.
