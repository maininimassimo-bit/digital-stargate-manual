# BKL-046 — Origine della perdita di copertura DQ in M20

Il confronto usa le stesse quattro visite del 2018 e le stesse 624 celle da 64 px dei ritagli estesi a 1800 arcsec. Valuta l’intersezione delle maschere sia a parità di pixel sul rivelatore, sia per direzione celeste. Per la direzione celeste proietta i centri dei pixel della prima visita con la WCS FITS e legge il pixel nativo più vicino in ogni visita. I bit DQ non sono interpolati. La chiusura del ciclo WCS, prima dell’arrotondamento, ha errore massimo misurato di 1,05×10⁻⁹ px.

| Coordinate e criterio | Celle che superano l’80% | Mediana dei pixel comuni validi |
| --- | ---: | ---: |
| Rivelatore, DQ zero | 0 | 36,68% |
| Cielo, DQ zero | 154 | 74,00% |
| Rivelatore, ignorando solo i bit delle sorgenti estratte | 624 | 99,98% |
| Cielo, ignorando solo i bit delle sorgenti estratte | 624 | 100,00% |

L’ultima coppia di righe è diagnostica. Applica la definizione IRSA dei flag di sorgenti estratte, bit 1 e 11, e continua a scartare qualsiasi altro flag. Nel rivelatore la mediana dei pixel esclusi soltanto da questi due bit è 62,99%; sul cielo è 25,99%. La perdita osservata deriva principalmente dal cambiamento della sovrapposizione delle maschere delle sorgenti. [Definizione delle maschere ZTF, § 10.3](https://irsa.ipac.caltech.edu/data/ZTF/docs/ztf_pipelines_deliverables.pdf#page=78)

Le 154 celle del confronto sul cielo si ripartiscono in 42, 31, 34 e 47 nei quattro settori, sopra le soglie numeriche di 128 totali e 24 per settore. Possono sostenere un protocollo distinto per il fondo a parità di porzione di cielo. Il criterio additivo e moltiplicativo già congelato richiede gli stessi pixel del rivelatore, dove rimangono zero celle. Questo incremento non ha eseguito un fit del fondo.

Per riprodurre, eseguire `diagnostica.py` passando la radice H:, le directory del trasferimento Orione/M20, della prova Cigno e del controllo M20 a 1800 arcsec, il runtime scientifico NumPy/Astropy e un nuovo percorso JSON. Impostare `OPENBLAS_NUM_THREADS=1`. I due riscontri sono identici e hanno SHA-256 `a517d6c97cd449879fa7265c8c2844566d4087273651aaafe61db23d56aefe35`. Nessun avvio di PixInsight o chiusura scientifica.
