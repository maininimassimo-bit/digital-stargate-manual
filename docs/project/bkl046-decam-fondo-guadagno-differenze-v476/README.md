# BKL-046 — Controllo della separazione tra fondo e guadagno su DECam

Il controllo DIFFUSE_BACKGROUND/2 riproduce esattamente v307 dai FITS M83 e NGC1365 sullo storage fisico. Su una fascia riservata valuta le due componenti e la correzione totale con il piano additivo e il guadagno iniettati. Il secondo metodo stima il guadagno sulle differenze verticali seconde dei soli tripli validi nel supporto di addestramento. Queste differenze annullano il piano additivo e mantengono il termine iniettato di guadagno, che varia lungo x. Stima poi il piano sul residuo originario. Il controllo numerico usa il bersaglio non perturbato come riferimento esatto.

| Riferimento e metodo | Correzione totale entro 5% | Entrambe le componenti entro 5% |
| --- | ---: | ---: |
| Posa distinta, fit congiunto | 23/24 | 0/24 |
| Posa distinta, differenze verticali seconde | 23/24 | 0/24 |
| Bersaglio esatto, fit congiunto | 24/24 | 24/24 |
| Bersaglio esatto, differenze verticali seconde | 24/24 | 24/24 |

Dodici dei 36 ritagli restano esclusi per supporto insufficiente. Con la posa distinta l'errore mediano del guadagno passa dal 104,1% al 95,3%, mentre l'errore mediano del totale resta circa 0,86%. Eliminare il piano nell'equazione del guadagno non risolve la separazione su questo campione. Il confronto controllato mostra il ruolo della corrispondenza tra le scene, senza identificare quale contributo di registrazione, PSF o contenuto causi l'errore. I termini iniettati sono sintetici e condividono le sei pose del test originale. Per un risultato fisico restano necessarie una calibrazione indipendente del detector e una prova riproducibile con PixInsight ammessa da R4.

Il replay carica dagli ZIP i sorgenti storici fissati e usa le funzioni originali di lettura FITS e WCS. Ricostruisce un runtime locale da sei wheel verificate. Il replay e la replica producono lo stesso JSON. Nessuna chiusura scientifica.
