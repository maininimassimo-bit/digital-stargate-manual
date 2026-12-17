# BKL-046 — Rilettura dei modelli nativi DBE v628

Sono state verificate le impronte di 222 reperti in tre archivi DBE della build 1706, oltre alle tre copie interne dei manifest. Il decoder ha confrontato bit per bit le matrici salvate nei 32 modelli e nei 32 target XISF Float64 con le ricevute originali.

I rapporti di RMSE nei casi contaminati, calcolati dai modelli decodificati rispetto ai fondi prescritti, sono pari a uno a smoothing zero. A smoothing 0,25 sono 8,57 e 5,08 per fondo costante e curvo. A smoothing 1 sono 18,84 e 4,78. Il rapporto è RMSE con pesi ignorati diviso RMSE con pesi applicati.

Il controllo a pesi uniformi conferma che la scala assoluta dei pesi, quando applicata, può cambiare il modello. Il gruppo con pesi ignorati è invariato. Si tratta di casi storici a dati espliciti. La verifica non testa nuovi campi o la scelta dei pesi sul cielo reale. Nessuna nuova esecuzione PixInsight.
