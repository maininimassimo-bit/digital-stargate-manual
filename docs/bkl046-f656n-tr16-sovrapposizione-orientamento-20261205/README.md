# BKL-046 · Sovrapposizione attesa per la coppia TR16 a 91″

Il controllo riproduce le misure pubbliche e proietta le coordinate Gaia al tempo della visita riservata. Con il centro dal catalogo MAST, è stata ruotata a passi di 0,25° l'impronta nominale UVIS, un rombo da 162″ per lato con angolo di 86,1°. I conti ignorano il varco fra i chip, le distorsioni e i rifiuti fotometrici della posa riservata. I margini 5″ e 10″ sono estensioni lungo gli assi del rombo, non misure dell'errore di puntamento. [Geometria UVIS STScI](https://hst-docs.stsci.edu/wfc3ihb/chapter-6-uvis-imaging-with-wfc3/6-4-uvis-field-geometry)

| Posa pubblica | Ritagli iniziali | Massimo nel rombo nominale | Massimo con margine 10″ | Conteggio nel cerchio circoscritto con margine 10″ |
| --- | ---: | ---: | ---: | ---: |
| icdh05coq | 91 | 33 | 41 | 54 |
| icdh05cqq | 78 | 25 | 36 | 48 |

Con il centro fissato al puntamento di catalogo, neppure il cerchio circoscritto con margine raggiunge le 60 sorgenti. Il cerchio include qualsiasi rotazione del rombo ipotizzato. La coppia resta quindi a bassa priorità anche per un controllo esplorativo combinato sui due chip. L'esito riguarda le geometrie simulate: la WCS e i pixel della posa riservata restano da verificare.

Due esecuzioni hanno prodotto rapporti byte-identici. [Riscontro fotometrico del lato pubblico](../bkl046-f656n-tr16-coppia-91arcsec-20261205/riscontro.json)
