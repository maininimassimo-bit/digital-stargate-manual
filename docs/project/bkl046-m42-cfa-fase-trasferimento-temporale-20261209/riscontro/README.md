# BKL-046 — Trasferimento della correzione di fase CFA nella stessa notte

Il replay delle 16 pose RAW Canon EOS 40D di M42 riproduce il riscontro di partenza. I due blocchi da otto pose condividono la stessa notte. Il fit apprende quattro coefficienti dalle 20 stelle di addestramento sul blocco donatore. Sul blocco destinatario, la metrica usa le 24 stelle di verifica. I soli offset di posa sono ricalcolati dalle stelle di addestramento. [Piano congelato](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/9741733f1c07bb96d5e766e438eac9ded0d9f163)

| Direzione | RMS senza correzione | RMS con coefficienti Canon 6D | RMS con coefficienti Canon 40D dall'altro blocco |
| --- | ---: | ---: | ---: |
| Prime → ultime otto pose | 0,05857 mag | 0,05809 mag | 0,05774 mag |
| Ultime → prime otto pose | 0,05429 mag | 0,06255 mag | 0,05400 mag |

Per i coefficienti trasferiti dalla stessa camera, entrambi gli intervalli appaiati per stella al 95% includono zero. Per il trasferimento Canon 6D verso il primo blocco, l'intervallo resta interamente sopra zero, coerente con il peggioramento. I due versi riusano le stesse stelle e la stessa notte. La prova fra notti a strumento invariato resta aperta. Due esecuzioni hanno prodotto lo stesso riscontro. Zero avvii di PixInsight o chiusure scientifiche.