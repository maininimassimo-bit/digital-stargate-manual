# BKL-046. Sensibilità delle ali PSF F606W al rumore spazialmente correlato

Riproduzione esatta del modello con ERR diagonale sulle 22 sorgenti già qualificate. Per ciascuna sorgente misuriamo nell'anello di fondo la correlazione dei pixel vicini lungo entrambi gli assi, dopo aver sottratto il fondo per quadrante, diviso per ERR corretto per area ed escluso gli estremi. Generiamo rumore gaussiano separabile AR(1) con i coefficienti a un pixel misurati nell'anello. Come prova di sensibilità imponiamo anche un coefficiente 0,5 su entrambi gli assi, sopra i valori osservati. Lo stesso insieme di innovazioni alimenta i due modelli, le tre ipotesi di rumore e i cinque fondi. Riadattiamo la PSF sul nucleo con i pesi diagonali già fissati.

| Campo | Correlazione mediana a un pixel X / Y | ERR diagonale | AR(1) stimato nell'anello | AR(1) con coefficiente 0,5 |
|---|---:|---:|---:|---:|
| 47 Tuc | −0,001 / 0,025 | 11/16 | 11/16 | 7/16 |
| Grande Nube di Magellano | 0,311 / 0,273 | 4/6 | 4/6 | 3/6 |

Il conteggio indica le sorgenti in cui il modello a fuoco variabile riduce L2 e aumenta l'errore sul flusso integrato simultaneamente per tutti e cinque i fondi in almeno 487 delle 512 simulazioni. I coefficienti misurati conservano le stesse sorgenti sopra soglia del modello diagonale. Con correlazione 0,5, cinque scendono sotto soglia.

I residui nell'anello possono includere struttura del cielo oltre al rumore del rivelatore. Per esempio nella Grande Nube la discrepanza assoluta mediana fra correlazione misurata a due pixel e previsione a due pixel dell'AR(1) è 0,085 lungo X e 0,059 lungo Y. La simulazione è quindi una prova di sensibilità alla struttura locale, senza una stima completa della matrice di covarianza. Fondo e centroidi restano fissati secondo protocollo, il campione resta selezionato e la variabilità fra visite resta da misurare. Nessuna prova PixInsight.

Riproduzione su DSG-Shared con Python 3.12, NumPy 2.3.5, Astropy 7.2.0 e OPENBLAS_NUM_THREADS=1. Passare a misura.py il protocollo, la directory degli archivi su H, la directory BKL046-WFC3-EE-ammassi-v1, la directory BKL046-WFC3-LMC-F606W-PSF-v1, le dipendenze BKL046-ACS-WFC-runtime-7.2.0 e una nuova directory di rapporti. Le due serie di risultati verificati coincidono byte per byte. consolida.py produce sintesi.json a partire dalle due sottocartelle di rilettura.
