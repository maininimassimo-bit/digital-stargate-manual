# BKL-046 · SMP31 · Confronto delle ali con Mosaic II

Si usano le due pose Mosaic II con copertura sufficiente, sei
pose brevi DECam e la posa DECam da 590,7106 s. Le misure stellari
sono eseguite nel sistema FITS di ciascuna immagine. I centroidi
vengono poi riportati in ICRS con gli stessi attributi, per
stimare la traslazione locale fra le immagini. Si convolge
ciascun ritaglio con la PSF empirica dell'altro, su griglia
tangente comune. I pixel DQ non zero sono esclusi prima
della convoluzione. La calibrazione stellare impiega stelle di
stima e verifica disgiunte. Non si adatta la nebulosa.

Si misura la forma rinormalizzata a flusso unitario sul supporto
comune, richiedendo almeno il 90% dell'anello. Nei 14 confronti
interstrumentali candidati, uno è escluso per insufficiente
copertura astrometrica stellare.

| Anello | Coppie DECam–Mosaic II qualificate | RMS relativo della forma |
| --- | ---: | ---: |
| 1,5–2,5″ | 0/14 | — |
| 2,5–3,5″ | 4/14 | 11,50–22,59% |
| 3,5–5,0″ | 13/14 | 10,44–85,40% |

Le due pose Mosaic II hanno supporto comune dell'87,3% a
2,5–3,5″ e del 100% a 3,5–5″. Nell'anello esterno il loro
scarto di forma è 11,80%. La posa DECam da 590,7 s differisce
dalle due pose Mosaic II del 33,79% e del 31,48% nello stesso
anello, nei rispettivi confronti a PSF comune.

I filtri c6009 e N662 hanno risposte distinte. Il confronto
mantiene le differenze di banda, gli effetti residui di PSF e
il fondo locale. L'anello esterno non è un sostituto osservativo
del nucleo saturo. La differenza fra strumenti non è attribuita
a un unico contributo.

Una prima esecuzione ha evidenziato l'incompatibilità diretta fra
i sistemi di coordinate FK5 e ICRS. La procedura pubblicata
misura in ciascun sistema originale e confronta i centroidi
in ICRS. Due ripetizioni hanno prodotto lo stesso SHA-256:
88d49049c3f7fa0d3495e3db1affe05d13a69029274a9c93906ea9b6ca242965.

- [Candidati Mosaic II e maschere verificate](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/1910dcae3ee42902100294d793c03535bfd8d353)
- [Filtro c6009, SVO](https://svo2.cab.inta-csic.es/theory/fps/index.php?id=CTIO/MosaicII.Halpha)
- [Filtro N662, DeMCELS](https://arxiv.org/abs/2409.04846)
