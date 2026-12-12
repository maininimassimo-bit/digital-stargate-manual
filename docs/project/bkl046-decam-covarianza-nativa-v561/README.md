# DECam S12 — prova di un modello di covarianza nei pixel nativi

BKL-046, asse NOISE_FLUX/1. Sulle sei esposizioni InstCal analizzate in v553–v560 si stimano autocovarianze dei residui nativi pesati con la radice della varianza inversa ufficiale. Le strisce pari di ciascuna visita forniscono 759–805 tasselli da 64 × 64. Da ogni tassello si sottrae un piano locale con esclusione iterativa degli scarti. L’autocorrelazione usa una normalizzazione comune ai ritardi e una finestra di Bartlett separabile con supporto fino a 8 o 24 pixel. La FFT include margini per misurare i ritardi lineari.

Le strisce dispari sono interamente escluse dalla stima e forniscono 627–728 aperture valide per raggio e visita. Si usano aperture circolari di raggio 8 e 12 e un anello da 18 a 24 pixel con gli stessi criteri di fondo di v558. La propagazione include i coefficienti negativi di sottrazione del fondo. La componente diagonale ricavata dagli stessi coefficienti deve riprodurre la previsione ufficiale a tolleranza relativa 10⁻¹².

| Raggio | Pesi diagonali ufficiali | Diagonale con varianza marginale stimata | Covarianza fino a 8 pixel | Covarianza fino a 24 pixel |
| ---: | ---: | ---: | ---: | ---: |
| 8 | 1,456–1,661 | 1,009–1,333 | 0,215–0,518 | 0,156–0,391 |
| 12 | 1,564–1,867 | 1,047–1,453 | 0,215–0,539 | 0,152–0,398 |

La tabella riporta la dispersione robusta osservata divisa per il sigma previsto. Entro ±10% dall’unità rientrano 0/12 verifiche per i pesi ufficiali, 3/12 per la sola correzione marginale e 0/12 per ciascun modello con covarianza. Il modello a 24 pixel sovrastima il sigma delle aperture selezionate in tutte e sei le visite. Nei tasselli di stima, le correlazioni fra pixel adiacenti sono 0,176–0,554 in x e 0,177–0,558 in y. I tasselli e le aperture di fondo seguono filtri di selezione diversi. Struttura astrofisica o strumentale residua nei tasselli potrebbe contribuire alla sovrastima. Questo esperimento respinge il trasferimento diretto di questo modello stazionario alle aperture di fondo selezionate.

Il rapporto contiene i kernel completi delle sei visite e le metriche sulle strisce di verifica. Due esecuzioni hanno prodotto lo stesso JSON. SHA-256 di `riscontro.json` `ab77febee7b35b41819636b6a342d93ca7d12ee0d7ea67eda0cbe0123e6ceffd`.
