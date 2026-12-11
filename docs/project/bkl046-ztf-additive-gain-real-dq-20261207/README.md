# BKL-046 — Separazione tra fondo additivo e guadagno su supporto ZTF

Uso riquadri disgiunti da 64 px dei FITS ZTF grezzi di Orione e M20. Un riquadro entra se almeno l'80% dei pixel è finito e ha DQ zero. La sua mediana fornisce il livello locale osservato. Nel banco, due coefficienti moltiplicano la stessa onda diagonale. Il termine di guadagno è anche proporzionale al livello locale e al fattore di illuminazione imposto. I coefficienti della prova mista valgono 16 DN ciascuno, con il guadagno espresso come effetto in DN al livello nominale. Il rumore iniettato sulle differenze di cella è gaussiano indipendente da 1 DN. Il banco esclude ogni settore per intero da tutti i livelli durante la stima.

Il confronto principale mantiene due misure per cella in entrambi i casi. La tabella riporta il numero di condizionamento mediano, la RMSE mediana del coefficiente di guadagno e l'errore mediano della previsione nei settori esclusi.

| Campo | Celle | Livelli imposti | Condizionamento | RMSE guadagno (DN) | RMSE previsione (DN) |
| --- | ---: | --- | ---: | ---: | ---: |
| Orione | 2186 | 1,00 / 1,00 | 271,64 | 3,10 | 0,01883 |
| Orione | 2186 | 0,95 / 1,05 | 39,60 | 0,46 | 0,02200 |
| M20 | 2286 | 1,00 / 1,00 | 120,51 | 1,20 | 0,01999 |
| M20 | 2286 | 0,95 / 1,05 | 37,98 | 0,42 | 0,02090 |

Nel banco il contrasto di illuminazione noto rende più separabili i due coefficienti. La bontà della previsione spaziale, da sola, distingue poco tra i due casi. La prova usa le maschere e i livelli di cielo realmente osservati; ampiezza, perturbazioni, livelli relativi e rumore sono imposti. Le foto originali provengono da ZTF/IPAC. Restano da verificare la separabilità fisica con flat e fondo indipendenti, il rumore correlato e il comportamento nella prova nativa. Nessuna chiusura scientifica.

Prima di interpretare i risultati è stato aggiunto il controllo con due illuminazioni uguali per separare l'effetto della diversità da quello del numero di misure. Il codice verifica le impronte delle quattro immagini fissate dal soggetto scientifico, controlla il caso analitico a ranghi uno e due e riproduce il riscontro byte per byte con NumPy 2.3.5 e Astropy 7.2.0.
