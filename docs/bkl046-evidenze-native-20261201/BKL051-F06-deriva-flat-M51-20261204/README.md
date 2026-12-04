# BKL-051 · F06 M51 · deriva e struttura dei residui dei flat

Il controllo usa i dieci flat UInt16 di CAL-SERIES-04 del materiale F06 fissato. Il lettore rilegge gli XISF, verifica le impronte del file e dell'header, controlla il blocco allegato e decodifica i campioni senza clipping. Le 45 combinazioni esplorative comprendono le cinque coppie disgiunte del disegno. Le altre coppie riutilizzano pose e quindi non aumentano a 45 il numero di osservazioni indipendenti. [Documentazione XISF di PixInsight](https://pixinsight.net/dev/index.php?page=1)

| Riscontro | Valore osservato |
| --- | ---: |
| Varianza campionaria della differenza, cinque coppie del disegno | 262.370–262.839 ADU² |
| Varianza campionaria della differenza, tutte le 45 combinazioni | 262.213–262.897 ADU² |
| Variazione della media da prima a ultima posa in circa 70 s | −730 ppm |
| Scarto regionale massimo dopo aver stimato la scala fuori dalla regione, cinque coppie | 133 ppm |
| Scarto regionale massimo nella stessa verifica, tutte le coppie | 154 ppm |

Le nove regioni sono quelle del disegno F06. Per ogni regione, la normalizzazione usa solo i pixel esterni. Sulle cinque differenze del disegno, una scomposizione delle somme dei quadrati riproduce esattamente la varianza e attribuisce alle medie di riga e colonna insieme meno dello 0,085% della variazione spaziale. La correlazione orizzontale a un pixel e positiva in tutte le cinque coppie (0,00327–0,00439). La correlazione tra mappe di coppie diverse alla stessa coordinata rimane tra −0,00073 e +0,00048. Il confronto con uno spostamento fissato di 32 pixel e descrittivo e viene riportato insieme alle coordinate corrispondenti.

Ogni analisi e stata eseguita due volte con rapporto byte per byte identico. Il risultato delimita la stabilita osservata nella singola serie, in ADU. Guadagno fisico, rumore di lettura in elettroni, significativita e controlli nulli qualificati restano aperti. Il collaudo ha usato gli ingressi fissati in sola lettura e nessuna esecuzione PixInsight.