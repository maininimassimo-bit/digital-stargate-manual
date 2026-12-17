# BKL-046 · Origine della perdita di copertura dopo sfocatura

Il calcolo riproduce esattamente il confronto di risoluzione e isola il contributo di ciascun gruppo di immagini e della maschera stellare. Applica la soglia originaria del 50% di copertura sia in apertura sia in anello. Le combinazioni alternative servono solo a misurare il supporto geometrico. Non generano nuovi contrasti né cambiano la selezione del protocollo.

| Sfocatura nominale | Tutte le immagini | Solo le quattro HST | Solo le due DeMCELS | Sola maschera stellare | Tutte senza maschera stellare |
| --- | ---: | ---: | ---: | ---: | ---: |
| 0″ | 4 | 4 | 10 | 10 | 8 |
| 1,5″ | 1 | 1 | 7 | 7 | 8 |
| 2,5″ | 0 | 0 | 7 | 7 | 8 |
| 3,5″ | 0 | 0 | 7 | 7 | 8 |

Le colonne indicano le aperture idonee su 12. Con la stessa maschera stellare e a ciascuna larghezza, l’intersezione delle quattro pose HST lascia lo stesso insieme di aperture idonee dell’intersezione di tutte le immagini. A 2,5″ omettere una sola immagine consente al massimo un’apertura, mentre a 3,5″ non ne recupera alcuna. La rimozione della maschera mostra il peso della sua interazione con la copertura HST e lascerebbe contributi stellari nel campione. Una replica richiede immagini HST con supporto meglio distribuito dopo i controlli di qualità e una verifica separata della PSF del prodotto DeMCELS.

Per riprodurre usare verifica.py con gli stessi argomenti del confronto delle aperture e un nuovo output. [Confronto di risoluzione](../30dor-risoluzione-contrasto-20261203/README.md)
