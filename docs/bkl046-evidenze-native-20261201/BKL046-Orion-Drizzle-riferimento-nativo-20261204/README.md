# BKL-046 · Ingressi di riferimento per confrontare Drizzle ACS e PixInsight

Il pacchetto contiene 44 ritagli scientifici XISF Float32 e 44 controlli DQ, derivati dai FLC F658N già verificati di Orione. Ripete gli scarti in apertura del riscontro congelato e separa tre passaggi del ponte verso PixInsight. Il WCS completo viene approssimato da una mappa affine locale, il segnale con fondo sottratto viene codificato in Float32 con un piedistallo di 0,5 e la mappa dei pesi con DQ viene confrontata con pesi unitari. I controlli modificano soltanto i fotositi già esclusi dalla DQ.

Ogni caso usa una delle scale 0,05″ e 0,025″ per pixel e una delle due fasi. I casi discriminanti già identificati sono raggio 0,10″ con pixfrac 1 e raggio 0,25″ con pixfrac 0,7. L'effetto massimo dell'approssimazione affine è 0,00681 punti percentuali sullo scarto di flusso. Nei casi ammessi, l'effetto massimo del passaggio a Float32 con piedistallo è 0,000064 punti percentuali.

| Apertura e pixfrac | Scala | Fase zero | Fase mezzo pixel |
|---|---:|---:|---:|
| 0,10″ / 1 | 0,05″ | 44/44 | 44/44 |
| 0,10″ / 1 | 0,025″ | 44/44 | 44/44 |
| 0,25″ / 0,7 | 0,05″ | 38/44 | 43/44 |
| 0,25″ / 0,7 | 0,025″ | 44/44 | 43/44 |

L'omissione della DQ è ammessa solo quando la mappa dei pesi resta identica nei pixel che contribuiscono all'apertura e la perturbazione sui fotositi esclusi cambia il rateo di al massimo 0,005 punti percentuali. Otto casi non superano il controllo sui pesi. In uno dei controlli esclusi l'iniezione cambia il rateo di 0,709 punti percentuali. Gli otto casi restano nel piano come controlli negativi e richiedono un meccanismo DQ qualificato in ogni confronto scientifico.

Il piano conserva entrambe le direzioni della matrice matematica, il centro dell'apertura e i parametri di conversione del rateo. La convenzione XDRZ di origine e direzione, l'equivalenza dei supporti e la risposta del decoder Float32 devono ancora essere verificate nel processo PixInsight build 1719, dopo ammissione R4. L'archivio è un riferimento offline e non contiene un launcher.

Due esecuzioni hanno riprodotto piano e ZIP byte per byte. Lo ZIP è archiviato su H con SHA-256 1b1905e51734c13c4c9faf980ffd1f5e54743b3d79265f8807f8eed0f2eb7e9a. Per riprodurre, passare a verifica.py la radice dell'archivio, una directory di uscita vuota, il runtime Astropy/NumPy e il runtime Drizzle 2.2.0.

[Riscontro fotometrico indipendente](../BKL046-Orion-F658N-Drizzle-apertura-indipendente-20261204/README.md) · [Controllo della registrazione e rettifica FK5](../BKL046-Orion-F658N-registrazione-LOO-20261204/README.md)
