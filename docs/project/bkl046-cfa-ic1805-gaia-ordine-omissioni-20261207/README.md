# IC 1805 · Sensibilità della preferenza fotometrica alle omissioni

Una seconda implementazione ricostruisce tutti i P90 di disaccordo fra metà del confronto Gaia/CFA. Ogni omissione usa le stesse stelle nei due metodi, nelle due calibrazioni e nelle tre geometrie. Sul campione comune di otto stelle in tutti i canali, il CFA diretto in verde e il debayer anticipato in blu sono entrambi favoriti in tutte e sei le configurazioni dopo ognuna delle otto omissioni singole. Il risultato congiunto si mantiene in 22 delle 28 omissioni doppie.

| Canale sul proprio supporto | Scelta unanime nelle sei configurazioni senza omissioni | Omissioni singole con la stessa unanimità | Omissioni doppie con la stessa unanimità |
| --- | --- | ---: | ---: |
| R, 8 stelle | Esito misto | — | — |
| G, 11 stelle | CFA diretto | 9/11 | 38/55 |
| B, 8 stelle | Debayer anticipato | 8/8 | 25/28 |

Sul campione verde di 11 stelle, due omissioni doppie favoriscono il debayer in tutte le configurazioni. In rosso, delle 28 omissioni doppie, sei favoriscono sempre il CFA diretto e una sempre il debayer. Il rapporto conserva anche le differenze estreme e i conteggi per singola stella. Le omissioni si sovrappongono e non stimano la frequenza su un nuovo campo.

Per riprodurre, passare a ometti.py il riscontro JSON del precedente trasferimento fotometrico Gaia/CFA di IC 1805. Due esecuzioni hanno prodotto lo stesso JSON. Restano aperti il trasferimento scientifico nativo e la copertura di ulteriori acquisizioni.
