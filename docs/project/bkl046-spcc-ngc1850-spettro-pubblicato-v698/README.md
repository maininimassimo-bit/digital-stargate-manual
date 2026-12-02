# BKL-046 · NGC 1850 · riscontro con il catalogo di Kamann v698

I tre picchi HST dello studio v691 trovano una controparte nel catalogo fotometrico Kamann et al. entro 0,021″. La procedura usa le posizioni medie F502N e F673N, l'origine astrometrica della sorgente Gaia 4661271076597871488 e una soglia di corrispondenza di 0,09″. La lista è congelata dal cono di 2,5″ che contiene 48 sorgenti. La riduzione pubblicata costituisce un controllo esterno delle posizioni e dei rapporti fotometrici. Può condividere immagini HST con lo studio e quindi non si assume indipendenza osservativa. [Catalogo CDS](https://vizier.cfa.harvard.edu/viz-bin/VizieR-3?-source=J%2FMNRAS%2F518%2F1505) · [Kamann et al.](https://academic.oup.com/mnras/article/518/1/1505/6795941)

| Distanza dal bersaglio | ID Kamann | Separazione dal picco HST | F656N rispetto al bersaglio, catalogo |
| --- | ---: | ---: | ---: |
| 0,64″ | 6811 | 0,007″ | 5,80% ± 0,29 punti percentuali |
| 1,18″ | 6897 | 0,017″ | 5,90% ± 0,34 punti percentuali |
| 1,38″ | 6225 | 0,020″ | 6,29% ± 0,37 punti percentuali |

Le incertezze sono la propagazione diagonale dei soli errori di magnitudine del catalogo. Per la più vicina il rapporto è coerente con la mancata rilevazione in F656N nel test v691, che recupera solo 2/68 iniezioni al 5%. Gli altri due rapporti sono inferiori alle misure di apertura v691 (8,04% e 10,03%). Il confronto non assegna la differenza a variabilità, poiché metodi, fondo e correzioni possono produrre effetti diversi. Il picco isolato F656N del 2010 non ha una controparte entro 0,09″. Il record più vicino è a 0,434″ e non è associato.

Per la coppia usata nel confronto HST–MUSE, la sorgente più debole è la 617 e la seconda la 61. Il rapporto F656N di catalogo è 0,15205 ± 0,00169, contro 0,15094 e 0,15255 nelle aperture HST v667 a tre e cinque pixel. Questo delimita il confronto al rapporto di flusso F656N della coppia.

## Spettro pubblicato

La relazione del catalogo conferma l'entrata 338 della tabella spettrale e il nome ngc1850id000000617.fits. Il collegamento di download fornito da VizieR reindirizza al servizio CDS che ha restituito HTTP 404. Anche i percorsi equivalenti provati non hanno restituito il FITS. Non è stato misurato un rapporto dallo spettro pubblicato. [Relazione CDS per 617](https://vizier.cfa.harvard.edu/viz-bin/VizieR-6?-source=75181505&-out.all&-corr=FK=Id&-out.max=9999&Id===%20%20%20%20617)

## Riproduzione

Passare a incrocia-catalogo.py la radice dell'archivio BKL-046 e la directory v698. Gli ingressi originali sono conservati su H:. Si usa il cono della sorgente 617 salvato in v693, un cono della stessa ampiezza presso la seconda stella in v698 e la relazione spettrale VizieR. Due esecuzioni hanno prodotto JSON identici. Nessuna chiusura scientifica BKL-046.
