# BKL-046 · UVIS F814W, verifica del veto pesato sulla PSF

Il controllo usa le maschere DQ e il supporto di ricampionamento di NGC 3972 e NGC 5584. La PSF standard sceglie le aperture. Il riscontro usa cinque miscele di piani di fuoco adiacenti e quattro fasi subpixel non utilizzate dal selettore. Ogni libreria usa la propria griglia di nodi. La misura di riferimento è riprodotta byte per byte prima di valutare il veto. [Librerie PSF UVIS STScI](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/psf)

| Criterio | Aperture mantenute | Aperture mantenute con perdita simulata oltre il 5% | Aperture respinte senza perdita simulata oltre il 5% |
| --- | ---: | ---: | ---: |
| Almeno 80% dei pixel validi | 3.305 | 1.126 | 0 |
| Centro valido | 3.162 | 983 | 0 |
| Risposta pesata stimata almeno 95% | 2.215 | 56 | 20 |
| Risposta pesata stimata almeno 97% | 1.940 | 1 | 240 |

L'unico caso residuo con soglia 97% è a 5 px nella prima visita di NGC 5584. La soglia più severa migliora la selezione a costo di perdere campione utile. I conteggi comprendono due campi, due visite per campo e due raggi. Il riscontro usa una sorgente di prova nella posa di riferimento e la maschera comune. Mancano il flusso di stelle osservate, l'errore di centratura misurato e la convalida su visite e sorgenti indipendenti. Le soglie sono diagnostiche. NOISE_FLUX/3 resta aperto. Zero prove native e zero chiusure scientifiche.

| Artefatto | SHA-256 |
| --- | --- |
| Fascicolo su H | 3aae4946c0503241727e118375e81678684578bc7c4a18ae84eff2a9e0d154ea |
| Riepilogo, riprodotto byte per byte | 4a4e38734822f6adedfe9a9eed344bb90f9c3a9fad2f7357516c7d66c1e70712 |
| Protocollo | b6c99aeaaedd9914ecde60a607a61bf3fb4f29ac942d891429e921f7c78c9488 |
