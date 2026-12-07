# BKL-046 · Colore B−R rispetto agli spettri Gaia XP su stelle riservate

Il banco riusa le identità astrometriche, le stelle di stima e quelle di verifica già congelate con le previsioni Gaia XP. Si ricalcolano i flussi blu e rosso sulle stesse celle in entrambi i metodi e in entrambe le metà, con apertura da sei pixel nativi, fondo affine e soglia del 95% di copertura comune. Si media il colore strumentale delle due metà. I confronti conservano lo stesso insieme di stelle fra i due metodi e fra le due calibrazioni. Risultano 16 stelle di stima e 16 di verifica su M8–M20, 12 di stima e 8 di verifica su IC 1805. Le esclusioni per supporto insufficiente sono riportate nel JSON.

Per ogni modello di risposta si stima uno zero cromatico dalla sola calibrazione A sulle stelle di stima, con pendenza unitaria. La tabella usa lo stesso zero, derivato dal deposito CFA, per entrambi i metodi e riporta il 90° percentile del residuo assoluto sulle stelle di verifica.

| Campo | Modello ottico | CFA diretto A / B | Debayer anticipato A / B |
| --- | --- | ---: | ---: |
| M8–M20 | Sony QE, UV/IR, L-Pro | 0,137 / 0,153 mag | 0,121 / 0,133 mag |
| M8–M20 | Siril IMX571, L-Pro | 0,180 / 0,194 mag | 0,149 / 0,163 mag |
| IC 1805 | Canon stock, 400–720 nm | 0,067 / 0,067 mag | 0,070 / 0,070 mag |
| IC 1805 | Canon stock, 410–690 nm | 0,068 / 0,068 mag | 0,070 / 0,070 mag |

Stimare uno zero distinto per metodo sulle stesse stelle di stima mantiene il verso del confronto in entrambi i campi. I modelli ottici approssimano la risposta effettiva delle camere e la prova usa piccoli campioni appaiati. I risultati riguardano il residuo cromatico condizionato allo zero e alla risposta assunta. La calibrazione assoluta dell'efficienza spettrale e la prova nativa restano aperte.

Riproduzione con Python 3.12. Passare a `confronta-gaia.py` la radice con i banchi verificati, la directory del runtime scientifico, la directory delle DLL e un nuovo percorso JSON. Due esecuzioni hanno prodotto lo stesso SHA-256 541914afb7771171355ae9751f8f62cf123fee74a79acb4f6ed965d34002dc1e. PixInsight è rimasto chiuso.
