# BKL-046 · VPHAS+ Hα/r, confronto del fondo diffuso

Il nuovo controllo ripete esattamente il rapporto di supporto VPHAS+ verificato. Richiede gli stessi campioni validi in NB_659, r VPHAS+, PS1 r e nelle quattro notti ZTF. Per VPHAS+ richiede lo stesso CCD nelle due bande e almeno 20 campioni comuni su 25 per cella. Con confidenza almeno 90 restano 1.042 celle ZTF, poi raggruppate su 325 pixel SHASSA distinti. Si confrontano la mediana delle quattro visite ZTF riportate a una scala comune, NB_659 e SHASSA Hα. Il piano affine e la regressione con r VPHAS+ sono stimati sui tre quadranti di addestramento e valutati nel quarto.

| Apertura larga | Pixel SHASSA | ZTF–NB_659, piano | ZTF–NB_659, piano+r | ZTF–SHASSA, piano | ZTF–SHASSA, piano+r | NB_659–SHASSA, piano+r |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Centrale | 129 | 0,71 | 0,15 | 0,59 | 0,51 | 0,22 |
| Periferica | 109 | 0,60 | 0,14 | 0,59 | 0,37 | 0,52 |

I coefficienti sono correlazioni di rango. Escludendo un quadrante alla volta, il segno dei residui ZTF–NB_659 cambia in entrambe le aperture larghe. La soglia 50 conferma l'attenuazione. La soglia 100 cambia molto il supporto, con 134 celle ZTF complessive e 70 pixel SHASSA, perciò viene conservata come analisi di sensibilità. Le pendenze NB_659 per ADU r addestrate a confidenza 90 variano da 0,52 a 0,72 secondo il quadrante escluso.

La banda r contiene Hα. Il controllo condizionale può assorbire parte della riga insieme al continuo e i valori residui non hanno una calibrazione di flusso. Il criterio scientifico resta aperto. I due replay hanno dato byte identici. Le sorgenti VPHAS+ complete e le mappe di confidenza sono identificate in riscontro e nel pacchetto di qualità precedente.

- [VPHAS+, risposta della banda NB_659 e calibrazione](https://doi.org/10.1093/MNRAS/STU394)
- [Qualifica dei pixel e mappe di confidenza](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/95e31a8023ab6be4134dbc92d2b1809fd31027fa)
