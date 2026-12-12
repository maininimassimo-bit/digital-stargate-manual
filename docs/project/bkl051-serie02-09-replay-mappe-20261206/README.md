# Riproduzione numerica delle mappe native delle serie 02–09

Su DSG-Shared sono stati riletti 60 XISF originali e otto archivi nativi e ricostruite 16 mappe Float64, una di media e una di varianza campionaria per ciascuna serie. La replica sequenziale di Welford con conversione UInt16 mediante il reciproco Float64 di 65535 coincide esattamente con tutti i 95.109.120 valori nativi. Per ogni mappa sono stati inoltre confrontati il file di lavoro e la copia trattenuta.

Il riferimento indipendente a momenti interi misura, sulle otto serie, scarti assoluti massimi di 2,22 × 10⁻¹⁶ sulla media e 2,93 × 10⁻¹⁸ sulla varianza normalizzata. Due esecuzioni hanno prodotto lo stesso rapporto, SHA-256 372a215cd501c7775ca28ad8b5e07b70dbb85d580f81fc57119864e504b28f0d.

Il materiale copre le serie storiche 02–09. Il confronto riguarda i valori dei pixel; il replay della catena operativa, le calibrazioni 00–01 e la qualifica fisica del sensore sono fuori da questo riscontro. PixInsight non è stato avviato.

Per riprodurre, usare verifica-serie.py con la radice BKL051 su K: e un nuovo output. Lo script usa NumPy, gli archivi nativi indicati nel rapporto, gli XISF originali indicati nei manifest e le funzioni del verificatore BLU06 con impronta fissata, disponibile nello stesso repository sotto bkl051-f06-ricostruzione-mappe-interi-20261206.
