# BKL-046 — Covarianza a corto raggio nelle esposizioni ACS di N11B

Otto FLC originali, quattro per filtro, due CCD per esposizione, 64 finestre da 64 × 64 pixel per CCD. Si verifica l'impronta di ogni FLC prima della lettura. I residui sono ottenuti sottraendo un piano locale pesato, dividendo per ERR e applicando due soglie di clipping robuste. Il controllo Gaussiano a pixel indipendenti usa gli stessi ERR, maschere condivise e procedura di detrend. Il rapporto misurato è la varianza della somma di quattro residui standardizzati in blocchi 2 × 2 disgiunti, divisa per la somma delle quattro varianze marginali.

| Filtro | Clipping | Rapporto osservato | Controllo indipendente |
| --- | ---: | ---: | ---: |
| F658N | 4 MAD scalate | 1,065–1,290 | 0,979–1,011 |
| F660N | 4 MAD scalate | 1,011–1,055 | 0,988–1,007 |
| F658N | 6 MAD scalate | 1,084–1,326 | 0,978–1,011 |
| F660N | 6 MAD scalate | 1,021–1,063 | 0,988–1,010 |

Intervalli tra le mediane delle otto combinazioni esposizione–CCD per filtro. Per ogni combinazione si usa la metà delle finestre con minore dispersione robusta osservata. A soglia 4, la correlazione mediana con i pixel adiacenti va da 0,019 a 0,109 in F658N e da 0,004 a 0,036 in F660N tra le due direzioni.

Il risultato misura struttura residua nelle immagini calibrate prima di Drizzle. Può includere segnale astronomico residuo, fondo strutturato o effetti della calibrazione. La selezione delle finestre e il clipping rendono la stima condizionale. Il fattore 2 × 2 non va moltiplicato per quello della covarianza di uscita. Per aggiornare l'incertezza del rapporto fotometrico serve stimare una covarianza locale con controlli indipendenti e propagarla usando gli stessi pesi di Drizzle, fondo e aperture.

I rapporti completi su H: sono identici byte per byte. SHA-256 `5f619dfab4271b2aedaab62206c1ebc324f51dc251102812ca8322db0b0dd71d`. Nessuna esecuzione PixInsight e nessuna chiusura scientifica.
