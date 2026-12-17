# BKL-046 · Visita ZTF dell'8 giugno 2018 e copertura M20 tra epoche

Il ritaglio da 1100″ e la maschera nativa completa provengono dall'archivio pubblico IRSA. La maschera completa riproduce i 1.181.569 pixel del ritaglio archiviato, con la stessa WCS nei controlli. Tutte le 111 stelle di controllo passano la misura e la larghezza equivalente mediana è 2,819″.

Con l'aggiunta della visita la copertura 2018 a due osservazioni sale da 224 a 226 pixel SHASSA. Richiedendo una visita per campione per ciascun anno si aggiungono quattro campioni all'interno delle celle già ammissibili. Il totale resta 247 pixel rispetto ai 250 richiesti. Il requisito di due visite per anno passa da 220 a 221 pixel. L'aggregato a due visite senza vincolo di anno resta a 252 pixel. Il confronto fotometrico fra epoche resta aperto.

Due avvii di verifica.py riproducono il precedente confronto a 18 visite e restituiscono lo stesso SHA-256 ca5fbedf0d0c53b7193d9a305907c37e0588069dafe2866955a8aa54d1f2eda4. Riproduzione con `verifica.py <radice-fonti> <scratch> <FITS-VPHAS> <radice-FITS-H> <cartella-FITS-nuovi> <rapporto>`. L'archivio H/K include entrambi i nuovi prodotti e il riproduttore della verifica della maschera. Nessuna prova nativa o chiusura scientifica.

- [API IRSA ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html)