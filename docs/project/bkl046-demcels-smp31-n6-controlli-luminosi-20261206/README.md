# BKL-046 · Controlli stellari vicini alla saturazione sul rivelatore N6

Nelle pose DeMCELS 810113 (800 s) e 810107 (30 s), versione calibrata `vx`, il censimento ha esaminato tutti i 4.194.304 pixel dell’amplificatore A di N6. La selezione ha cercato massimi locali su 7 × 7 pixel a partire dal 75% di `SATURATA` (46.251 ADU) e ha escluso il nucleo di SMP31. Le misure stellari confrontate richiedono lo stesso amplificatore, DQ pulita nell’apertura usata per il controllo del picco, assenza di saturazione e uno scarto fra centroidi non superiore a 0,5″.

Dei 76 massimi registrati, 24 soddisfano i criteri e 52 sono esclusi con motivazione. Il rapporto di flusso per secondo tra le pose, normalizzato con sei stelle di calibrazione più deboli, mostra uno scarto mediano di −4,16%, con estremi −8,40% e −2,26%. Dieci controlli superano il 5% di scarto assoluto. Tutti i 24 scarti hanno segno negativo. Il rapporto include anche nove stelle di calibrazione riservate alla verifica.

I due calcoli hanno prodotto JSON identici con SHA-256 `a5df6d0edeb79ea20f12f87d53d95761cb32b5b8dca960b9b3c455fc336d1e69`. I cinque pin degli ingressi sono registrati nel rapporto. Per replicare localmente, usare lo script nella struttura di cartelle indicata dalle costanti iniziali e gli ingressi verificati.

La misura usa una sola coppia di pose, con fotometria integrata a 2,5″ e senza uniformare la PSF in questo controllo. I 24 massimi non sono assunti statisticamente indipendenti. Lo scarto osservato entra nel bilancio delle incertezze di questa coppia. La linearità assoluta e il flusso del nucleo saturo restano da qualificare.
