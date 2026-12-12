# BKL-046 · SMP31 · Convoluzione reciproca con PSF stellare empirica

Il confronto usa le sei pose da 30 s e la posa da 590,7106 s
sulla stessa griglia tangente locale da 0,26 arcsec. Per ciascuna
immagine si costruisce una PSF empirica dalla mediana dei ritagli
stellari normalizzati, centrati e privati del fondo. I kernel hanno
peso non negativo e una finestra radiale rastremata. Il confronto
usa una PSF gaussiana campionata con centro e covarianza derivati
dal kernel empirico. La discretizzazione finita non garantisce che
i secondi momenti dei due kernel campionati coincidano esattamente.

In ogni coppia ciascuna immagine è convoluta con la PSF dell'altra.
Si usano da 3 a 15 stelle di stima per posa. Le stelle di verifica
sono escluse da tutti i kernel. La scala e lo spostamento stellari
della nebulosa sono quelli del confronto per notti precedentemente
archiviato. Per le misure di sola forma si rinormalizza ciascun
ritaglio al proprio flusso nell'apertura di 2,5 arcsec.

| Casi | Scarto RMS mediano, gaussiana | Scarto RMS mediano, empirica | Casi migliorati |
| --- | ---: | ---: | ---: |
| 60 confronti stellari, scala fissa | 5,23% | 3,21% | 42/60 |
| 60 confronti stellari, sola forma | 4,23% | 2,25% | 47/60 |
| 6 confronti della nebulosa, scala fissa | 4,65% | 2,95% | 4/6 |
| 6 confronti della nebulosa, sola forma | 3,08% | 1,38% | 6/6 |

Nel test la scelta della rappresentazione della PSF cambia lo
scarto di forma misurato su stelle escluse e nebulosa. Entrambe
le varianti di questo esperimento usano la convoluzione reciproca
e il medesimo campionamento. I confronti precedenti con
allargamento a PSF circolare non sono il controllo diretto di
questa prova. Una sola posa lunga, il riuso dei soggetti e il
campo locale limitano la generalizzazione. L'attribuzione causale
completa e la fedeltà dei nuclei realmente saturi restano aperte.

Due esecuzioni hanno prodotto lo stesso SHA-256 per il JSON:
2f956bb4143170d1b51c4cb184167852003c782cbbeefdf509f5aef68c2f184f.
