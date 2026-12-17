# BKL-046 · Rifiuto di cariche iniettate nei FLC F814W

L'esperimento introduce 768 depositi sintetici nei quattro FLC ACS/WFC da 10 s del progetto GO‑11677. Il disegno prevede quattro intensità di picco, due forme e 96 controlli senza iniezione. Ogni combinazione forma–intensità ha 96 posizioni distribuite sugli otto chip-posa. Le posizioni sono fissate prima della lettura delle maschere e hanno almeno due viste di confronto prive di segnale locale. Le iniezioni modificano solo le copie dei FITS calibrati, sommano la carica alla SCI e aggiungono la varianza di conteggio alla ERR. Il ricalcolo AstroDrizzle usa gli stessi parametri del riferimento.

| Forma | Picco in elettroni | Picchi respinti dopo l'iniezione | Impronte interamente respinte | Carica iniettata coperta |
| --- | ---: | ---: | ---: | ---: |
| Compatta | 15 | 25/96 | 25/96 | 26,0% |
| Compatta | 30 | 87/96 | 87/96 | 90,6% |
| Compatta | 60 | 96/96 | 96/96 | 100,0% |
| Compatta | 120 | 96/96 | 96/96 | 100,0% |
| Allungata | 15 | 18/96 | 1/96 | 10,8% |
| Allungata | 30 | 91/96 | 12/96 | 71,6% |
| Allungata | 60 | 96/96 | 60/96 | 93,4% |
| Allungata | 120 | 96/96 | 96/96 | 100,0% |

Nei controlli senza iniezione, i picchi respinti prima e dopo il ricalcolo sono rispettivamente 0/96 e 0/96. Le nuove marcature in quelle posizioni sono 0. Il rapporto conserva le transizioni appaiate, anche per i pixel già respinti in origine, e riporta separatamente le posizioni pulite prima dell'iniezione.

La prova misura artificialmente due forme di deposito su immagini calibrate. Non replica la fisica di un impatto reale o la redistribuzione della carica prima della calibrazione. La singola esecuzione AstroDrizzle è stata verificata sulle impronte. La valutazione delle maschere è stata rieseguita byte per byte. Nessuna chiusura scientifica è attribuita.
