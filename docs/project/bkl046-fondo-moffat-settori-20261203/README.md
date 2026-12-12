# Stima del fondo con PSF Moffat e contaminazione dell’anello

Il protocollo congelato fissa sei regimi, 256 gruppi da otto esposizioni per regime e un flusso della sorgente noto di 600,143 elettroni entro l’apertura. I quattro stimatori lavorano sugli stessi 12.288 frame sintetici. Gli intervalli t a 7 gradi di libertà sono calcolati sulle otto misure del gruppo. Le soglie diagnostiche richiedono bias assoluto entro 8 elettroni e copertura di almeno il 90%.

| Fondo e geometria | Media dell’anello, bias e copertura | Piano Huber, bias e copertura | Piano con esclusione di un settore, bias e copertura |
| --- | ---: | ---: | ---: |
| Uniforme | +0,52 e⁻, 242/256 | +6,48 e⁻, 245/256 | +6,48 e⁻, 245/256 |
| Gradiente lineare su mezzo anello | +655,65 e⁻, 0/256 | +7,08 e⁻, 248/256 | +7,08 e⁻, 248/256 |
| Fondo curvo su mezzo anello | +278,70 e⁻, 0/256 | −283,34 e⁻, 6/256 | −283,34 e⁻, 6/256 |
| Sorgente contaminante nell’anello | −299,04 e⁻, 0/256 | −106,30 e⁻, 68/256 | −106,30 e⁻, 68/256 |
| Un settore contaminato con gradiente | −440,37 e⁻, 0/256 | −310,67 e⁻, 0/256 | −204,33 e⁻, 71/256 |
| Due settori opposti contaminati | −875,99 e⁻, 0/256 | −595,11 e⁻, 0/256 | −557,43 e⁻, 0/256 |

Nel gradiente lineare su mezzo anello il piano Huber recupera il flusso entro le soglie con semilarghezza mediana di 126,8 elettroni, contro 81,4 per la media. Con un settore contaminato, la regola di esclusione si attiva in 692 frame su 2.048. La semilarghezza mediana sale da 82,7 a 151,7 elettroni e la copertura resta sotto soglia. Con la sorgente contaminante la mediana ottiene 168/256 intervalli coprenti e bias di −68,34 elettroni. Nessuno dei quattro stimatori supera le soglie in presenza di curvatura su mezzo anello o di contaminazione.

Il riscontro include anche la mediana, l’RMSE, il recupero senza rumore e il bootstrap appaiato. La riproduzione richiede Python, NumPy alla versione registrata nel riscontro e un thread OpenBLAS. Passare a verifica.py il percorso di protocollo.json e la directory dei pacchetti Python. Per questo test gli esiti delimitano il dominio degli stimatori. Frame osservativi, esecuzioni native e chiusure scientifiche restano a zero.