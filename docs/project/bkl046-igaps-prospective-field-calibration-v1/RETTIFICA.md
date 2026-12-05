# Rettifica dell'impronta del comparatore

Il protocollo originale rimane disponibile con SHA-256 6d2f59eb4561ab7619efc80bd6551d51b702e229f24619f0a4c80ee9d61d8272. L'applicazione si è fermata al controllo di impronta prima del calcolo degli errori di calibrazione. Nel protocollo era presente un carattere e in più nell'impronta del sorgente di calibrazione v105 già pubblicato.

La rettifica sostituisce esclusivamente quell'impronta con quella del sorgente effettivo del commit v105. I campi, le selezioni, gli input, i modelli, le metriche e le soglie sono quelli fissati nel protocollo originale. Il file delle misure per riquadro prodotto prima dell'errore resta quello usato dal calcolo corretto.