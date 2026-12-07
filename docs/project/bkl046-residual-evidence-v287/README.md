# BKL-046 — Rendiconto residuo v287

Sei evidenze M20 sono state rilette dai commit immutabili e confrontate byte per byte con le copie locali. L'addendum registra la sensibilità al profilo PSF simulato, il confronto fra rilevamento alla cieca e fit con posizioni note, l'effetto degli errori astrometrici sui flussi e i falsi bersagli nel controllo con la sola compagna luminosa. Le sei evidenze usano le stesse cinque coppie di immagini. Misurano ipotesi e metodi diversi sullo stesso campione.

Il rendiconto collega i riscontri a PSF_PIXEL/1, PSF_PIXEL/2, PSF_PIXEL/4, SATURATION_BLEND/2 e ai criteri Owner pertinenti. Conserva 4.920 requisiti e 14.521 criteri di tracciabilità. Restano aperti 25 assi in sette famiglie e 19 criteri Owner. Rimangono da verificare la generalizzazione a PSF variabili e sorgenti estese, la saturazione, l'esecuzione PixInsight e la consegna integrale del file di conoscenza.

Per rigenerare il rendiconto e l'addendum, eseguire `python -I -S -B consolida-v287.py fonti.json fonti NUOVA_DIRECTORY`. L'archivio contiene le otto fonti complete. Due esecuzioni hanno generato risultati identici byte per byte.

