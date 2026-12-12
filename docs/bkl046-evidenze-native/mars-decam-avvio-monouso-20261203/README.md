# BKL-046 — avvio monouso DECam

Collaudo offline su DSG-Shared, 3 dicembre 2026. Un processo testimone Python ha riletto lo script di avvio e restituito la sua impronta. Windows ha respinto una scrittura mentre il file era in custodia. Il collaudo ha respinto un permesso scaduto, uno script difforme, un permesso senza autorizzazione, la perdita del vincolo dopo il consumo, la presenza simulata di PixInsight e la capacità insufficiente simulata. Una seconda chiamata di avvio sullo stesso oggetto è stata respinta in tutti i casi.

La decisione di autorizzazione, la verifica dell'eseguibile e il contesto R4 del test erano simulati. Il registro canonico era in sola lettura e active.json è rimasto identico. Il launcher è candidato alla successiva integrazione nel processo padre R4. Nessuna prova nativa o accettazione scientifica.
