# BKL-051 · M51 · Composizione offline sui dieci flat

Il banco su DSG-Shared ha usato dieci flat UInt16 reali, da CAL-010 a CAL-019 del gruppo CAL-SERIES-04. L'intake Python ha mantenuto aperti dieci handle di lettura sui file fissati e il runner ha verificato le impronte del file e del payload prima di decodificare ciascun ingresso. Il produttore JavaScript della candidata ha elaborato tutti i flat e le cinque coppie nell'ordine del piano. I verificatori Python hanno accettato 25 eventi base e 7 eventi di coppia nella sequenza emessa. Il produttore ha respinto una seconda esecuzione sullo stesso oggetto.

I verificatori hanno respinto quattro variazioni della sequenza. Sono state alterate separatamente le impronte del file sorgente e del payload, è stato anticipato un evento di coppia prima della lettura richiesta ed è stato omesso l'evento terminale.

| Mappa Float64 | Campioni verificati | Errore assoluto massimo sul calcolo indipendente | Limite del confronto |
| --- | ---: | ---: | ---: |
| Media | 5.944.320 | 2,220446049250313 × 10⁻¹⁶ | 3 × 10⁻¹⁶ |
| Varianza campionaria | 5.944.320 | 1,7211709488207383 × 10⁻¹⁸ | 3 × 10⁻¹⁸ |

Il calcolo indipendente usa somme e somme dei quadrati intere sui payload originali. I file Float64 del banco sono stati salvati e riletti in una directory di prova. Il banco ha eseguito il codice del produttore con Node.js e ha simulato le chiamate di lettura e scrittura normalmente fornite da PixInsight. La cartella output della candidata è rimasta vuota. Questa evidenza riguarda la composizione e la coerenza numerica offline. Restano da verificare il caricamento e il salvataggio XISF nell'applicazione, la supervisione nativa e il rilascio attraverso il coordinatore. Nessuna ammissione richiesta, nessun avvio PixInsight e nessuna chiusura scientifica.

Il dossier locale sullo storage K contiene runner, configurazione, traccia, mappe e riscontro. SHA-256 del manifest del dossier `7b91bc0753705b584c171efce92e783a6c40faf2e85650a65372869a2521b1f0`.
