# BKL-046 · Ricostruzione dei 708 rapporti storici

La verifica ha inizializzato un archivio Git bare nuovo e ha acquisito l’albero di una revisione immutabile della PR #659. Prima del trasferimento ha controllato che nessuno dei 675 oggetti richiesti fosse già presente. Ha poi scaricato quei blob da GitHub e ne ha verificato percorso, dimensione, SHA-256 e identificativo Git. Sono compresi i tre originali pubblicati dopo la verifica precedente, agli ordinali 0460, 0510 e 0647.

| Origine | Rapporti riletti | Byte originali |
| --- | ---: | ---: |
| GitHub | 675 | 95.366.692 |
| Archivio residuo su H | 33 | 829.814.887 |
| Totale | 708 | 925.181.579 |

I 33 originali residui sono stati riletti dallo ZIP locale e verificati contro l’inventario storico, senza esportarne il contenuto. Non compaiono nell’albero Git esaminato. La ricostruzione integrale dei 708 rapporti usa entrambe le origini. Per completare la consegna da GitHub occorrono ancora la destinazione autorizzata, il trasferimento dei residui e la rilettura remota. La base di conoscenza consolidata v1.146 è una voce distinta e resta fuori da questa verifica. [Inventario dei residui](../../bkl046-evidenze-native-20261201/BKL046-consegna-residui-33-20261203/README.md)

Per riprodurre inizializzare un archivio Git bare nuovo e acquisire soltanto la revisione indicata nel riscontro, con profondità 1, senza tag e con filtro blob:none. Poi passare a verifica.py la radice dell’archivio coordinatore, l’archivio Git nuovo e una directory di uscita priva di riscontro.json. Lo script scarica i 675 blob in una richiesta e rilegge lo ZIP da H. Nessuna chiusura scientifica è attribuita a questo controllo.