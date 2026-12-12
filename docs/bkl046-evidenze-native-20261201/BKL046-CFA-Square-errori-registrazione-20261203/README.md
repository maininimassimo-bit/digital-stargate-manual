# BKL-046 · Errore di registrazione con quattro fasi CFA

Il controllo prende i quattro pattern Bayer e le quattro fasi CFA del test Square già congelato. I campioni di ingresso sono calcolati alle posizioni vere. Le intersezioni del ricampionamento usano invece gli spostamenti dichiarati, con errori di 1/8 e 1/4 di pixel nativo. Sono confrontati un errore comune alle pose e un errore di segno opposto tra pose. Il rapporto comprende 120 combinazioni e due pixfrac.

In tutte le combinazioni i 256 pixel sono coperti e il flusso totale sul ritaglio coincide con il riferimento. L’apertura stretta contiene tutto il segnale analitico ideale. La ricostruzione esatta ne conserva l’83,33% nella stessa apertura a causa della distribuzione su impronte native. Con un errore comune di 1/4 di pixel, la frazione scende al 62,50% e il massimo spostamento del centroide lungo un asse è di 0,25 pixel.

Con errori opposti di 1/4 di pixel, il flusso nell’apertura è 63,89–69,44% per pixfrac 1 e 73,10–76,39% per pixfrac 0,7. Le differenze riguardano il posizionamento e la misura locale di un segnale compatto, con il flusso integrato e la copertura controllati separatamente.

Il test usa un singolo profilo rettangolare integrato su pixel uniformi. Non sostituisce un confronto astrometrico e fotometrico su pose reali, altri kernel o un’esecuzione PixInsight.

Riproduzione con Python 3.12. Passare a verifica.py una cartella di uscita vuota e la cartella del controllo Square sui quattro pattern Bayer. Il risultato senza disallineamento riproduce esattamente copertura e flusso del controllo congelato.
