# BKL-046 · Contrasto locale nei FITS candidati di Orione e M20

Misura offline sui FITS candidati prima di SPFC, con Gaia DR3/SP Small Set. Le posizioni sono proiettate all'epoca delle esposizioni usando il moto proprio disponibile. Per ogni posizione si confronta il centro Gaia con quattro centri spostati di 20 pixel lungo gli assi dell'immagine.

L'indice è la differenza tra la mediana nel disco di raggio 2 e la mediana dei pixel con DQ zero nell'anello da 8 a 12 pixel, divisa per 1,4826 volte la deviazione assoluta mediana dei pixel dell'anello. Per ciascuno dei cinque centri, il disco di raggio 7 deve risultare interamente utilizzabile secondo la maschera del FITS e almeno il 75% dell'anello deve avere DQ zero. Le differenze sono calcolate soltanto sulle posizioni che soddisfano i criteri in tutti e cinque i centri e hanno dispersione positiva in tutti gli anelli.

| Campo | Limite Gaia G | Posizioni sul FITS | Supporto DQ al centro Gaia | Supporto comune | Centro sopra tutti i propri controlli | Mediana della differenza appaiata |
|---|---:|---:|---:|---:|---:|---:|
| Orione | 14,91 | 370 | 262 | 237 | 237 | 317,70 |
| Orione | 19,5 | 404 | 289 | 261 | 260 | 292,32 |
| M20 | 14,91 | 2.991 | 2.750 | 2.270 | 2.253 | 83,87 |
| M20 | 19,5 | 3.426 | 3.134 | 2.583 | 2.540 | 72,74 |

La differenza appaiata sottrae a ciascun indice centrale la mediana dei suoi quattro controlli. Gli anelli possono sovrapporsi e i controlli possono includere stelle vicine o aloni. L'indice descrive il contrasto locale e non stima il rapporto segnale-rumore fotometrico, la completezza o un tasso di associazione. Le due soglie di magnitudine sono annidate. Il confronto non si estende alle posizioni escluse dal supporto comune.

L'esito riguarda i FITS candidati prima dell'esecuzione PixInsight. Restano da verificare la configurazione Gaia effettiva nella prova ammessa, i prodotti SPFC e il confronto fotometrico sui calibratori appaiati. I record del catalogo, i FITS e le posizioni individuali non fanno parte di questo documento.
