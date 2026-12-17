# BKL-046 · Perturbazioni di allineamento sul nucleo saturo di NGC 104

La prova riproduce il banco ACS NGC 104 con una sorgente e una posa lunga ammissibile. Si sposta solo la guida rispetto all’allineamento nominale stimato sulle ali. Il riferimento breve resta fisso. Per ciascuna ampiezza, tutti gli spostamenti confrontano la stessa intersezione di pixel e mantengono la soglia originale del 97%.

Con ±0,25 pixel rimangono due delle quattro configurazioni nominali, da cui si ottengono otto confronti direzionali. Il raccordo da 3 pixel mantiene l’errore assoluto di flusso entro 1,82% e il residuo al bordo tra 64,05 e 108,01 e−/s, rispetto a circa 60,32 e−/s a spostamento nullo. Il raccordo da 2 pixel resta entro 3,01% di errore di flusso. Il raccordo netto supera il 5% in due confronti. Con ±0,50 pixel nessuna configurazione conserva il supporto richiesto.

Il peggioramento del residuo e la perdita di supporto aggiungono un secondo controllo rispetto alla prova NGC 288. Le misure sono limitate a una sorgente e le configurazioni riusano entrambe le pose brevi. Il criterio SATURATION_BLEND/4 resta aperto.

Eseguire `verifica.py` con la radice dei pacchetti ACS, `protocollo.json` e un nuovo rapporto. Il codice e il risultato base sono verificati per SHA-256 prima della riproduzione. Le due repliche sono identiche.