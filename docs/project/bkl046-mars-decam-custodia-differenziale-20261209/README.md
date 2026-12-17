# BKL-046 MARS · Custodia dei tre ingressi differenziali DECam

Il passaggio da SPFC a MGC ammetteva solo le impronte del FITS Orion originale e del FITS M20. Il componente candidato accetta ora il campo Orion con un braccio esplicito tra `original`, `gradientOnly` e `gradientAndSources`. Ogni valore è associato a una sola impronta del manifesto differenziale congelato. L'identità del braccio resta nel riscontro del file e nella risposta attesa dall'invocazione.

Su DSG-Shared il collaudo ha usato i tre FITS custoditi sul K: fisico e XISF sintetici corrispondenti. Ha verificato 8.376.324 campioni e 1.089 coordinate WCS per ciascun braccio. Un processo Windows separato ha potuto rileggere i file sotto custodia mentre scrittura, rinomina ed eliminazione sono state respinte. Le risposte incrociate hanno lasciato gli handle trattenuti fino alla prova di uscita simulata. I due ingressi storici senza braccio, Orion e M20, conservano il comportamento precedente.

Il componente è pronto per la revisione e il collegamento al padre candidato. La risposta di prova e gli XISF sono sintetici. Restano da verificare la risposta del processo PixInsight ammesso, la scala dei modelli nativi e la compatibilità dell'apertura MGC con gli handle trattenuti. Il collaudo non ha richiesto ammissioni.

Per ripetere il collaudo, passare a `collaudo.py` un nuovo percorso di rapporto, la directory delle dipendenze Astropy/NumPy, la radice dei moduli di custodia Windows, la directory FITS verificata e una directory temporanea locale. Gli SHA-256 dei moduli di custodia sono fissati nel collaudo. [Custodia dei FITS](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/b547d61c7684e570584aa798d17af318ff608a9c)
