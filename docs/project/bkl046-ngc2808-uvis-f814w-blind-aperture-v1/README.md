# BKL-046 — Rilevamento e fotometria d'apertura su NGC 2808

Il rilevatore scorre le quattro immagini SCI senza coordinate o forma delle iniezioni. Misura tutte le aperture rilevate, con fondo locale stimato dall'anello e requisiti minimi di supporto. Le coordinate note entrano solo nell'abbinamento a posteriori. Il flusso differenziale sottrae l'apertura d'archivio sulla stessa scena, con lo stesso centro e la stessa maschera.

| Maschera | Coppie persistenti rilevate in entrambe le pose | Coppie misurate in entrambe | Coppie entro il 5% | Transitori rilevati | Transitori misurati con residuo positivo |
| --- | ---: | ---: | ---: | ---: | ---: |
| DQ256 prima delle iniezioni | 48/59 | 43/59 | 43/59 | 49/59 | 48/59 |
| DQ256 ricalcolata | 44/59 | 42/59 | 35/59 | 4/59 | 3/59 |

Con la maschera ricalcolata, il conteggio a supporto noto arrivava a 47 coppie entro soglia. Il rilevamento e l'apertura trovano 35 di quelle 47 coppie e nessuna delle altre 12. Sull'intero gruppo di 59, restano 15 coppie senza rilevamento in entrambe le pose, due senza supporto sufficiente dopo il rilevamento e sette con flusso fuori soglia dopo la misura.

Il confronto mostra la perdita rispetto a una misura che usa le posizioni e il supporto noti. Usa ancora una scena d'archivio della stessa posa per sottrarre il flusso preesistente. Le esecuzioni confrontano due maschere DQ256. Non includono le regole di riammissione, la stima del profilo ottico, immagini combinate o calibrazione scientifica. Zero chiusure.
