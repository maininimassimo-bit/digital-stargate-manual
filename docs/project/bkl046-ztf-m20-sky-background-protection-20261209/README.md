# BKL-046 — Protezione del segnale diffuso nel fondo celeste M20

Il test riproduce il risultato senza protezione sulle stesse 154 celle e sugli stessi quattro settori. Esamina 54 configurazioni su due coppie di visite. Nella stima del fondo esclude una maschera ellittica da 2, 2,5 o 3 sigma, con centro noto oppure traslato di 64 o 128 pixel. La maschera viene applicata soltanto alle celle di stima. Il P90 della previsione comprende sempre tutte le celle del settore escluso, anche quelle dentro la maschera.

Una configurazione passa il controllo congiunto se nelle due coppie conserva il 90–110% del segnale sintetico e il P90 di nessun settore aumenta di oltre il 10% rispetto allo stesso modello senza maschera. Le soglie sono fissate nel protocollo.

| Modello | Iniezione centrale, configurazioni che superano entrambi i criteri | Iniezione spostata |
| --- | ---: | ---: |
| Costante | 8/9 | 6/9 |
| Affine | 2/9 | 9/9 |
| Quadratico | 0/9 | 0/9 |

La protezione recupera il flusso entro tolleranza in 53/54 configurazioni, ma solo 25/54 superano anche il criterio sul fondo. Otto impostazioni superano entrambi i criteri in tutte e due le posizioni. Con il centro corretto e raggio 2 sigma, il modello costante conserva circa il 97% del segnale centrale e supera il controllo sul fondo. L’affine conserva circa il 96% dello stesso segnale, con un aumento massimo del P90 dell’11,42%, appena oltre la soglia stabilita. I piccoli spostamenti di maschera cambiano le celle escluse e quindi il fit. La prova non qualifica una traslazione intenzionale per l’uso scientifico.

La geometria fornita deriva dalla forma iniettata. Resta da verificare una maschera costruita su osservazioni indipendenti e resta aperto il collaudo nativo.

Per riprodurre, eseguire `proteggi.py` passando la radice H:, le directory della prova Orione/M20, del Cigno, dei ritagli M20 a 1800 arcsec, del controllo DQ in coordinate celesti e del precedente modello sul cielo, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. Impostare `OPENBLAS_NUM_THREADS=1`. I due riscontri sono identici e hanno SHA-256 `58f7686f0349f957d9d47cad7946d6baf08d9332efc99460e7ef5a6a2bd0ade7`.
