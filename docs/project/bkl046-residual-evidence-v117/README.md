# BKL-046 ? Stima della PSF con famiglia e larghezza libere

Su 24 scene sintetiche ho confrontato lo stesso stimatore con profilo e larghezza fissati alla verita' e con questi parametri liberi sulla griglia. I due confronti usano gli stessi 256 campioni per scena. Il centro, il fondo e l'ampiezza sono stimati in entrambi. Le immagini simulate combinano rumore di Poisson e rumore di lettura gaussiano di 4 elettroni RMS per pixel.

| Elettroni della sorgente | Scene | Errore di flusso al 90&deg; percentile maggiore con forma libera | Errore di centro al 90&deg; percentile maggiore |
|---|---:|---:|---:|
| 250 | 12 | 12 | 4 |
| 10.000 | 12 | 0 | 0 |

Per la Moffat da 0,55 px e 250 elettroni alla fase (0,4 e 0), il 90&deg; percentile dell'errore di centro passa da 0,141 a 0,200 px e quello del flusso integrato dal 14,18% al 24,73%. La famiglia corretta viene selezionata in 109 campioni su 256. In altre fasi l'errore di centro non cresce sempre. Il confronto usa l'ampiezza totale del modello, distinta dal flusso misurato in un'apertura finita.

Il replay riproduce byte per byte riepilogo e stime. Un secondo programma ricostruisce le metriche dagli indici dei 2.178 candidati e dalle ampiezze salvate. La griglia ha passo 0,1 px e include i parametri veri. Gli esiti riguardano sorgenti sintetiche circolari isolate e descrivono uno stimatore discreto con pesi calcolati dai dati osservati. Servono casi fuori griglia, forme ellittiche, immagini indipendenti e misure native per estendere il risultato. PSF_PIXEL/1, PSF_PIXEL/2 e NOISE_FLUX/1 restano aperti.
