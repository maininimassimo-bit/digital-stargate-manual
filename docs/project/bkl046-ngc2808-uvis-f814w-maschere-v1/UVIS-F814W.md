# BKL-046 · Ricalcolo delle maschere F814W WFC3/UVIS su NGC 2808

Il replay offline di DrizzlePac 3.11.0 ha prodotto otto maschere dei raggi cosmici per GO‑11665 visita 05. Le due pose da 50 s sono state elaborate insieme, così come le pose da 1195 e 1210 s. Sono stati verificati gli hash dei quattro FLC originali, della base del guest e delle otto maschere. Il controllo fotometrico usa la nuova maschera solo dove la seconda posa dello stesso gruppo copre il pixel ed esclude quattro pixel al bordo. Le altre flag DQ e l'astrometria di riferimento sono conservate.

| Esito sui 124 casi | DQ d'archivio | Maschere rigenerate |
| --- | --- | --- |
| Traccia satura oltre il perimetro | 46 | 46 |
| Centro breve non verificato | 26 | 16 |
| Supporto comune insufficiente | 52 | 62 |
| Misure entro il 5% | 0 | 0 |

Dieci casi in più raggiungono il controllo del supporto comune. Tutti i 62 casi ammessi al controllo restano sotto i requisiti per la misura. La prova documenta l'esito per questo campo e questa configurazione e aggiunge zero chiusure scientifiche. Le prove future richiedono copertura e riferimenti brevi indipendenti sufficienti.

Lo ZIP di custodia sul volume fisico H: contiene le otto maschere, i log, i manifest e il riscontro fotometrico. La ricevuta associa l'hash dell'intero ZIP agli hash dei singoli membri.

