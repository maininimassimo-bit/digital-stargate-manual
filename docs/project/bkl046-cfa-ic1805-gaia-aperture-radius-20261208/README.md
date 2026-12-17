# BKL-046 · IC 1805, effetto del raggio sull'ordine del debayer

Il test riproduce il banco delle pose Canon RGGB con la geometria nominale e due correzioni Gaia già congelate. Mantiene le due calibrazioni, i due metodi di ricostruzione, le metà temporali, la stessa scala d'uscita e il fondo affine nell'anello 9–12 pixel. Misura raggi aperture 4, 6 e 8 pixel nativi. Per ciascun canale si usano le stesse sorgenti con supporto sufficiente e flusso positivo in tutte le combinazioni di raggio, geometria e calibrazione. La replica verifica il riferimento a raggio 6 e mantiene le righe con supporto insufficiente.

| Canale | Stelle comuni | CFA diretto con P90 più basso a raggio 4 | Raggio 6 | Raggio 8 |
| --- | ---: | ---: | ---: | ---: |
| R | 8 | 4/6 | 5/6 | 6/6 |
| G | 11 | 6/6 | 6/6 | 0/6 |
| B | 8 | 0/6 | 0/6 | 6/6 |

Nel verde, il P90 del debayer meno quello del CFA diretto passa da +0,116–+0,180 punti percentuali a raggio 6 a −0,379–−0,094 a raggio 8. Nel blu passa da −0,267–−0,058 a +0,044–+0,096. La preferenza si inverte nelle stesse sei configurazioni senza cambiare stelle o annulus. Il confronto misura il disaccordo fra metà, non il flusso assoluto, e non sceglie un raggio da trasferire a un altro campo. Le sei configurazioni condividono le esposizioni.

Due esecuzioni hanno prodotto byte identici. Riprodurre con misura.py, passando la directory del trasferimento fotometrico Gaia/CFA, la radice delle fonti congelate, la directory NumPy, la directory delle DLL del runtime VC e un nuovo output. Impostare OPENBLAS_NUM_THREADS=1. Nessuna prova nativa o chiusura scientifica.
