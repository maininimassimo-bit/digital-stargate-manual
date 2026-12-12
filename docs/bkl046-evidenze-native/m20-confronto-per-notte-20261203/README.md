# BKL-046 · M20, confronto a tre strumenti per notte DECam

Controllo della sensibilità all'intersezione fra le quattro esposizioni DECam. Gli ingressi RAW sono ricampionati con le stesse geometrie, maschere DQ, soglie di saturazione, correzioni di overscan e propagazione Gaia. Il codice riproduce prima i campioni dell'intersezione a quattro esposizioni, poi usa le due esposizioni della notte 19 aprile 2024 e, separatamente, le due della notte 24 aprile. Restano fissi i due riferimenti SkyMapper comuni, il reticolo delle zone [0,1] e [1,1] e il minimo di otto sottotessere appaiate.

| Notte DECam | Punti centrali DECam prima degli incroci esterni | Casi con warp Pan-STARRS1 | Sottotessere comuni nei warp | Sottotessere comuni con stack |
| --- | ---: | ---: | ---: | ---: |
| 19 aprile 2024 | 326 | 18 | 1–7 | 11–12 |
| 24 aprile 2024 | 321 | 18 | 1–7 | 11–12 |

L'intersezione a quattro esposizioni conserva 314 punti centrali. Separare le notti recupera punti ma nessuna delle nove esposizioni singole Pan-STARRS1 con prodotti già verificati raggiunge la soglia in una delle due zone. Gli stack la superano in entrambe le notti. In [0,1] la correlazione RAW tra le due esposizioni DECam della stessa notte passa da +0,564 il 19 aprile a −0,582 il 24 aprile, sul supporto comune con gli altri strumenti definito per ciascuna notte. Le due notti riutilizzano lo stesso riferimento Pan-STARRS1 e non hanno supporti identici. Il risultato conferma che la ripetibilità periferica DECam dipende dal campione e dalla notte, senza identificare la causa. Nessuna prova nativa o chiusura scientifica.

I campioni puntuali sono conservati su H: e O:. L'impronta SHA‑256 di `punti-per-notte.json` è `967469e937d20fd8fdd87f7cfcfcbaeffed590119f8136ca008ec091db33c5bd`. Il JSON del confronto conserva le mediane appaiate e i conteggi.

## Riproduzione

`esporta.py` ricostruisce i campioni a partire dai RAW, da InstCal e da Gaia. Passare la cartella di uscita, il runtime Python 3.12 con Astropy 7.2.0 e NumPy 2.3.5 e l'archivio coordinatore BKL‑046 su H:. `confronta.py` aggiunge, prima del percorso H:, il volume delle analisi precedenti da cui legge i campioni SkyMapper e Pan-STARRS1.

