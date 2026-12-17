# BKL-046 · Dove cercare la nuova copertura M20 tra epoche

Il calcolo riparte dai 247 pixel SHASSA con almeno una visita per campione in ciascun anno. Una nuova visita perfettamente valida nel 2018 potrebbe coprire al massimo 22 pixel aggiuntivi, arrivando a 269. Nel 2019 il massimo è quattro, per un totale di 251. Una visita ideale in entrambi gli anni porterebbe il limite a 297. Se si richiedono due visite per anno, neppure una visita ideale per ciascun anno basta alla soglia: il limite è 247. Le coordinate pubblicate sono degli esempi di campioni che possono sbloccare celle e includono tutte le celle candidate del reticolo fissato.

Una ricerca pubblica IRSA ha restituito 68 esposizioni del 2019 su 12 notti assenti dal confronto. La visita 20190828201470 è stata recuperata e verificata contro la propria maschera. La larghezza stellare equivalente mediana è 2,427″ su 111 stelle. Con le stesse condizioni a 4″, la visita rende valido uno dei quattro pixel recuperabili dal 2019. La copertura tra epoche passa a 248, sotto il minimo di 250. Nessuna comparazione fotometrica tra epoche.

Due repliche riproducono il precedente aggregato e le nuove coordinate. Anche la valutazione della candidata è stata replicata. Le copie H/K includono i FITS e i metadati della visita. Per riprodurre usare `valuta.py` con le stesse directory della verifica dell'8 giugno, `qualifica-2019.py <radice-fonti> <cartella-visita>` e `valuta-candidata.py <radice-fonti> <cartella-visita>`.

- [API IRSA ZTF](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_api.html)