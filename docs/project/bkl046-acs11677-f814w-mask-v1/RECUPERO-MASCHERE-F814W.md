# BKL-046 · Recupero della carica F814W con maschere AstroDrizzle ricalcolate

AstroDrizzle 3.11.0 ha ricalcolato le maschere DQ 4096 sulle quattro esposizioni ACS/WFC da 10 s delle visite distinte di GO‑11677. Sono stati usati i FITS FLC d'archivio con l'astrometria Gaia verificata. L'esecuzione offline non ha effettuato la combinazione finale. I file crmask sono stati letti come maschere binarie separate, con zero per i pixel respinti. I FITS originali, gli altri bit DQ e le pose lunghe sono rimasti intatti. Il confronto usa 491.881 pixel originariamente marcati. Le nuove maschere mantengono 183.904 rifiuti, ne rimuovono 307.977 e ne introducono 23.734.

Delle 1.577 posizioni sorgente–posa breve con il centro originariamente respinto, 1.389 hanno superato il controllo con la maschera candidata. Entrambi i centroidi brevi sono diventati ammissibili in 4.372 dei 5.717 abbinamenti. Il supporto comune ha escluso 4.356 abbinamenti. Il confronto mantiene un'apertura da 12 pixel, almeno il 97% del supporto comune e due corone distinte per la stima del fondo.

| Misura | Esito |
| --- | ---: |
| Confronti fotometrici misurabili con due riferimenti brevi | 16 |
| Confronti entro il 5% con entrambi i riferimenti e le due stime di fondo | 15 |
| Coppie sorgente–posa lunga con almeno un confronto entro soglia | 7 |
| Stelle distinte con almeno un confronto entro soglia | 6 |
| Stelle entro soglia con tre riferimenti e la stessa apertura sulle quattro pose | 2 |

I 15 confronti positivi erano presenti anche nel controllo di sensibilità in cui il bit 4096 era escluso in memoria. Lo scarto massimo del confronto misurabile fuori soglia è stato del 5,40%. La verifica con tre riferimenti ha superato il criterio in tutte e tre le combinazioni candidate, su due stelle. I FITS originali e le maschere candidate sono identificati separatamente dalle impronte SHA‑256.

Il risultato documenta un recupero fotometrico empirico in un gruppo selezionato di candidati e in queste specifiche esposizioni ACS/WFC F814W. Restano da verificare la capacità della nuova maschera di respingere artefatti su una coorte di controllo indipendente e la generalizzazione ad altre scie e campagne. Nessuna chiusura di requisito scientifico è registrata. PixInsight è rimasto chiuso.
