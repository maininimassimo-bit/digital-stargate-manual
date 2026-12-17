# BKL-046 · Controlli di riferimento per fondo diffuso e gradiente

Quattro stimatori offline sono stati applicati separatamente ai tre FITS di Orione congelati. I modelli sono riletti dal valutatore MGC differenziale nel formato XISF zlib. Il fondo DECam è osservato. Il gradiente e le due sorgenti gaussiane sono iniezioni note.

| Stimatore | RMS spaziale relativo sul gradiente | Segnale recuperato, sigma 4 px | Segnale recuperato, sigma 192 px |
|---|---:|---:|---:|
| Piano robusto | 7,20% | 100,00% | 100,00% |
| Quadratica robusta | 0,50% | 100,00% | 98,22% |
| Mediane con sfocatura di 128 px | 2,46% | 100,00% | 27,88% |
| Mediane con sfocatura di 512 px | 13,97% | 100,00% | 93,17% |

Il gradiente costruito contiene termini lineari e una curvatura quadratica. La quadratica ha quindi una forma favorevole per questo caso. La sfocatura di 128 px recupera bene il gradiente secondo il solo RMS, ma sottrae circa il 72% del segnale diffuso. Le due misure separano un buon adattamento del fondo dalla conservazione del segnale. La replica ha prodotto lo stesso rapporto.

Questi riferimenti appartengono a un campo e a due scale di sorgente. Nessun modello MGC nativo è stato usato e nessuna chiusura scientifica è attribuita al confronto. [Valutatore differenziale](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/77596d8e1e7875e7e67fa97521a89c9fa2db5853)
