# BKL-046 · Applicazione delle maschere ai pixel del 2026

Ho applicato alle pose WFC3 GO-17905 la maschera per il solo bit 16 definita nel controllo v141. Le finestre pulite già ammesse conservano il centro 7×7 di v140. La posa di riferimento del 2009 conserva la selezione originale. Per recuperare una finestra del 2026 servono il solo flag dei pixel caldi, ERR valido, almeno 35 pixel trattenuti, il nucleo 3×3 pulito e il rispetto delle soglie di cielo e segnale. Entrambe le varianti devono misurare. Il controllo sulle ancore usa la variante simmetrica e i limiti congelati: 20 coppie, otto ancore per fit, P90 al massimo 0,25 px.

| Esito sui 20 confronti | Finestre pulite v140 | Dopo il mascheramento |
|---|---:|---:|
| Coppie alle quali si può applicare il confronto | 175 | 528 |
| Astensioni per copertura delle ancore | 19 | 9 |
| Astensioni per P90 sulle ancore | 1 | 11 |
| Confronti accettati | 0 | 0 |

Si recuperano 1.423 occorrenze singole nei piani del 2026, tra ancore e verifica. Di queste, 353 entrano in nuove coppie di verifica. I conteggi sono occorrenze tra pose e chip, con possibili ricorrenze della stessa stella. Nei confronti con abbastanza ancore, il P90 sulle ancore va da 1,035 a 1,973 px. Sui confronti valutabili per copertura, la variante diretta e quella simmetrica danno scarti comparabili, ben oltre il P90 del controllo a maschere assegnate del 2009.

Il recupero fisico di una misura non basta a qualificare l'associazione o la registrazione tra il 2009 e il 2026. Si conservano tutti i rifiuti. Resta da esaminare l'identità delle associazioni e separare il contributo di proiezione e rivelatore. Il replay riproduce gli stessi byte. Zero chiusure scientifiche e zero avvii PixInsight.
