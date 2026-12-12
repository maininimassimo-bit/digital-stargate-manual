# BKL-046 · Riscontro indipendente J-PLUS DR2 vicino a 390 nm

La ricerca sulle 33 sorgenti Gaia XP storiche ha trovato due oggetti J-PLUS DR2 nello stesso campo 62598. Le separazioni sono 0,035 e 0,146 secondi d'arco. Nelle quattro bande analizzate entrambi hanno flag e maschere a zero, CLASS_STAR superiore a 0,99 e incertezze di catalogo inferiori a 0,075 mag. La calibrazione DR2 usa il metodo dei loci stellari e delle nane bianche. Il confronto non usa i rilasci J-PLUS successivi ricalibrati con gli spettri Gaia XP.

Si confronta la differenza di colore tra le due sorgenti sullo stesso campo. L'operazione cancella un termine di zero comune del campo per ogni filtro. Le quattro curve di risposta di sistema sono coperte dalla griglia XP. I modelli conservano o azzerano i campioni negativi prima dell'interpolazione.

| Differenza di colore tra le due sorgenti | J-PLUS osservato (mag) | Gaia XP con segno (mag) | Gaia XP dopo azzeramento (mag) | Errori J-PLUS in quadratura (mag) |
| --- | ---: | ---: | ---: | ---: |
| J0378−J0395 | 0,1949 | 0,2454 | 0,0904 | 0,1073 |
| J0378−gSDSS | 0,0574 | 0,1430 | 0,0111 | 0,0839 |
| J0395−gSDSS | −0,1375 | −0,1024 | −0,0793 | 0,0684 |
| gSDSS−rSDSS | 0,0582 | 0,0691 | 0,0691 | 0,0111 |

La variazione di J0378−J0395 è 0,1550 mag. In quel colore il risultato con segno cade più vicino all'osservazione. Con J0378−gSDSS succede il contrario. Gli errori sono sommati in quadratura senza una matrice di covarianza. Una sola coppia non discrimina in modo conclusivo i modelli. Restano da qualificare la fotometria sui pixel, i termini spaziali nel campo e altre osservazioni.

Il replay conserva le 33 risposte CEFCA, i profili, le impronte e i dati fotometrici. Eseguire acquisisci.py DIRECTORY RISCONTRO_COPERTURA replay e confronta.py DIRECTORY DIRECTORY_XP DIRECTORY_PACCHETTI con Python 3.12. Nessuna prova PixInsight è stata eseguita.

Fonti [J-PLUS DR2](https://www.j-plus.es/datareleases/data_release_dr2) · [Servizio TAP CEFCA](https://archive.cefca.es/catalogues/jplus-dr2/vo_services.html) · [Risposte J-PLUS](https://www.j-plus.es/survey/instrumentation). Profili tabulati tramite SVO. Dati Gaia ESA elaborati da DPAC.
