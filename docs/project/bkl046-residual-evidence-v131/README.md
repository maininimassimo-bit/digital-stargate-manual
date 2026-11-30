# BKL-046 · Trasferimento dei centri con la WCS di pipeline

Ho riletto i quattro FLC GO-11444 e selezionato in ciascuno l'headerlet originale IDC_2731450pi. L'assegnazione SCI è verificata per estensione. La trasformazione conserva SIP, CPDIS e D2IM e passa il controllo di andata e ritorno su una griglia di 49 posizioni per chip. La WCS attiva Gaia eDR3 è usata per il confronto geometrico, mentre la misura riparte dall'headerlet di pipeline. [Descrizione STScI delle soluzioni WCS](https://hst-docs.stsci.edu/drizzpac/chapter-4-astrometric-information-in-the-header/4-5-absolute-astrometry)

L'allineamento iniziale cerca un offset sulle sole ancore, su griglia di 2 px entro ±96 px, poi esegue una rifinitura a passo intero. Un massimo al bordo della prima rifinitura ha richiesto una scansione più ampia, ancora sulle sole ancore. Si mantengono i criteri di selezione della prova precedente e le traslazioni finali per esposizione e metodo.

| Posa rispetto a iabj01yuq | Chip | Coppie ammesse, v129 → pipeline | Esito |
|---|---|---:|---|
| iabj01yvq | UVIS1 | 174 → 166 | valutato |
| iabj01yvq | UVIS2 | 148 → 144 | valutato |
| iabj01yxq | UVIS1 | 13 → 13 | insufficiente |
| iabj01yxq | UVIS2 | 9 → 7 | insufficiente |
| iabj01yzq | UVIS1 | 17 → 10 | insufficiente |
| iabj01yzq | UVIS2 | 8 → 3 | insufficiente |

Sulle 161 e 138 coppie comuni alle due procedure, il P90 della finestra 7×7 passa rispettivamente da 0,101 a 0,300 px e da 0,070 a 0,447 px. Lo scarto geometrico mediano tra WCS di pipeline e WCS attiva è circa 61–62 px nelle due pose valutabili. L'header attivo registra 454 e 452 corrispondenze in quelle pose, e 15 e 18 nelle altre due. Il risultato riguarda la procedura completa di allineamento con la WCS di pipeline; i numeri non isolano l'effetto del solo modello geometrico.

Il test non qualifica questa procedura per l'astrometria assoluta. Restano la replica in un'altra visita e un bilancio che includa qualità delle associazioni, errore di misura e covarianza Gaia. Il replay è identico byte per byte e il verificatore ricostruisce le associazioni e i percentili sulle coppie comuni. Zero esecuzioni native e zero chiusure scientifiche.
