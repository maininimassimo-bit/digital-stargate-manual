# BKL-046 — Limite di recupero dal supporto noto

Il replay considera tutte le 52 coppie persistenti sintetiche. Per ciascuna posa conserva gli elettroni differenziali verificati, il flusso previsto e il filtro sui bit DQ diversi da 4096. I limiti ideali usano la posizione nota delle iniezioni per riammettere il centro o l'intero supporto, anche dove una regola operativa non riammetterebbe quei pixel.

| Riammissione ideale | Coppie entro il 5% in entrambe le pose |
| --- | ---: |
| Nessuna, maschera ricalcolata | 34/52 |
| Solo il centro della posa primaria | 34/52 |
| Entrambi i centri | 38/52 |
| Intero supporto nella sola primaria | 35/52 |
| Intero supporto in entrambe le pose | 41/52 |

Delle 18 coppie fuori soglia con la maschera ricalcolata, quattro rientrano riaprendo entrambi i centri. Una diversa coppia rientra riaprendo il supporto della primaria. Altre due richiedono supporto ulteriore. Per le undici rimanenti, anche il limite con tutto il supporto aperto fallisce in almeno una posa per i bit DQ conservati.

I limiti descrivono il campione con supporto noto. La riammissione ideale in entrambe le pose non costituisce una regola di produzione né una prova con fotometria calibrata. Zero chiusure scientifiche.
