# BKL-046 · Riscontro indipendente Mayall Hα per due coppie in IC 1805

Mayall Mosaic I, posa da 50 s del 7 settembre 2007, filtro k1009. Ingressi
`tu455861.fits.fz` (scienza) e `tu455862.fits.fz` (DQM). Il rapporto è
sempre flusso della seconda componente diviso per quello della prima,
nell'ordine Gaia fissato dalla selezione IGAPS.

| Coppia | Separazione | Mayall Hα | IGAPS Hα | Pan-STARRS r |
| --- | ---: | ---: | ---: | ---: |
| 1 | 1,16″ | 0,589–0,598 | 0,650–0,667 | Riferimento a due picchi assente |
| 3 | 2,15″ | 0,325–0,344 | 0,324–0,348 | 0,290–0,305 |

Gli intervalli riportano i risultati dei tre profili analitici. Per la
coppia 3 la differenza Mayall rispetto a IGAPS resta entro l'1,2% a
parità di profilo. Per la coppia 1 Mayall risulta inferiore di circa
il 9–10%. I due strumenti e le epoche sono distinti. Le bande, il
campionamento e il trattamento del rumore differiscono. Senza
incertezze calibrate e una misura del continuo nella banda adeguata,
il riscontro non stabilisce un eccesso di emissione Hα.

La traslazione TNX stimata su stelle Gaia isolate è stata verificata
separatamente su 23 stelle nel CCD 5 e 21 nel CCD 8. L'errore mediano
è sceso rispettivamente da 1,67 a 0,59 pixel e da 1,19 a 0,58 pixel.
La posa da 5 s non ha raggiunto i criteri di segnale del controllo
astrometrico. La DQM ha zero flag nel supporto dei due fit pubblicati.
L'analisi di sensibilità alla soglia addizionale non scarta pixel del
supporto. Il fit usa pesi uniformi e tre forme circolari, Gaussian e
Moffat con beta 2,5 e 4,5.

Le misure per modello e gli SHA-256 dei due riscontri si trovano nel
[file di conoscenza](conoscenza-mayall-halpha-v1.json). Il fascicolo
`BKL046-IGAPS-coppie-Mayall-fotometria-v1.zip` conservato su H: e K:
ha SHA-256 `8681bb5949967b0b14db5c3d483c09ac6f6f4642889a2af51a2d2f91bc804159`.
Prove native e chiusure scientifiche per questo incremento: zero.

[Manuale del mosaico NOIRLab](https://noirlab.edu/science/sites/default/files/media/archives/documents/scidoc1203.pdf)
