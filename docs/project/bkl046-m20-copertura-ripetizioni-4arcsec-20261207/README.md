# BKL-046 · Copertura a 4″ per numero di visite ZTF in M20

Il programma riproduce il riscontro a 4″, mantiene le tre bande VPHAS+ e il minimo di 20 campioni validi su 25 per cella. Nei controfattuali varia solo il numero minimo di visite ZTF disponibili. Il controllo per campione permette una composizione diversa delle visite all'interno di una cella. Il controllo per cella richiede che gli stessi 20 campioni abbiano le stesse visite. Il rapporto include anche tutti i quindici sottoinsiemi fissi.

| Minimo visite | SHASSA con selezione per campione | SHASSA con visite comuni nella cella |
|---|---:|---:|
| 1 | 239 | 233 |
| 2 | 207 | 197 |
| 3 | 180 | 172 |
| 4 | 147 | 147 |

Il supporto VPHAS+ comune prima dei vincoli ZTF del kernel è 940 celle e 297 pixel SHASSA. La migliore coppia fissa, 22 giugno e 8 luglio 2018, conserva 189 pixel. Il massimo di 239 ottenibile con questo campione resta sotto i 250 richiesti. La selezione per campione richiede almeno 43 pixel aggiuntivi per mantenere due visite. Acquisizioni aggiuntive devono coprire i pixel mancanti e sostenere la calibrazione tra visite sul supporto sovrapposto. Nessun dato fotometrico o stato scientifico è promosso da questo controllo.

Riproduzione con `python -I -S -B verifica.py <radice-fonti> <scratch> <cartella-FITS-VPHAS> <riscontro-nuovo.json>`. I due avvii hanno prodotto SHA-256 eda44f2c028cdae237495a7424f27960c0aa88098fbe39f2b083345e834bb713.