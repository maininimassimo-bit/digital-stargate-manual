# BKL-046 · IC 1805, trasferimento delle correzioni Gaia alle aperture CFA

Le tre ricostruzioni usano le stesse 319 associazioni e conservano le calibrazioni, le patch raw e le larghezze dei kernel. Una usa gli spostamenti nominali. Le altre modificano soltanto gli spostamenti con le due stime congelate, ottenute dalle pose precedenti della stessa stella e dalle altre celle della stessa posa. L’ampiezza P90 dei due aggiustamenti è rispettivamente 0,115 e 0,123 pixel.

Le finestre utilizzabili per ciascun gruppo scendono dalle 256 della ricostruzione completa a 96 nel caso nominale ristretto e nella correzione storica, e a 88 per la correzione basata sulle altre celle. Restano 88 finestre condivise su 11 stelle, sotto la soglia già usata di 100. Il rapporto conserva l’esito di supporto e omette il confronto della dispersione per tutti gli otto gruppi di parità e calibrazione.

Sulle 14 aperture stellari con supporto comune, il massimo tra gruppi del P90 dello scarto assoluto di flusso fra kernel vale 0,81% in nominale, 1,29% con la correzione storica e 1,12% con quella della posa. Il corrispondente scarto di raggio RMS è 0,30%, 0,54% e 0,29%. Questi risultati sono descrittivi e condizionati alle aperture recuperate. Il miglioramento astrometrico osservato sulla sequenza non basta per qualificare una scelta di kernel.

Due esecuzioni hanno prodotto lo stesso rapporto. Per riprodurre usare verifica.py con gli argomenti del replay di sensibilità, sostituendo il rapporto delle due parità con il file vettori.json del riscontro Gaia e usando un nuovo output. Zero avvii di PixInsight e zero chiusure scientifiche. [Predicibilità rispetto a Gaia](../cfa-ic1805-gaia-predicibilita-20261203/README.md)
