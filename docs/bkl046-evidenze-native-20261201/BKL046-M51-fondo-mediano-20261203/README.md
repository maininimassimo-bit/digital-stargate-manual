# BKL-046 · Fondo medio e mediano nei RAW di M51

Il controllo mantiene le 276 aperture di fondo del rosso e le 274 del blu già ammesse. Riproduce il flusso con fondo medio e la sua varianza esatta, poi ricalcola il flusso con la mediana dell'anello. Entrambi i risultati sono normalizzati con la deviazione standard analitica dell'apertura con fondo medio.

| Canale | Dispersione robusta con media | Dispersione robusta con mediana | P90 assoluto con media / mediana |
| --- | ---: | ---: | ---: |
| Rosso | 1,16 | 1,21 | 1,79 / 1,87 |
| Blu | 1,02 | 0,99 | 1,87 / 1,91 |

Per 35 aperture prefissate per canale, 1.024 simulazioni gaussiane per apertura riutilizzano gli stessi campioni RAW ogni volta che concorrono a più pixel interpolati. La dispersione simulata con fondo mediano vale in mediana 1,023 e 1,025 volte quella analitica con fondo medio, rispettivamente in rosso e blu. Il controllo con fondo medio riproduce la previsione analitica con mediana di circa 1,01 nei due canali.

La mediana lascia la dispersione vicina alla scala prevista per il fondo medio in questo campione. Il risultato riguarda i fondi selezionati e tre pose della stessa serie. Restano aperti il rumore sul segnale stellare, l'effetto sulle sorgenti contaminate e la verifica nel prodotto nativo. Zero avvii di PixInsight e zero chiusure scientifiche.

Il replay richiede `--sources`, `--packages`, `--vc` e un nuovo `--output` e verifica il programma e il rapporto precedenti mediante SHA-256.
