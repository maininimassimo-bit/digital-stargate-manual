# BKL-046 — Geometria dell'illuminazione per le pose M20 già congelate

Il confronto rilegge undici pose ZTF r, CCD 8 quadrante 1, con fondo mediano acquisito dallo stesso stadio dei log. Quattro appartengono al confronto iniziale e sette alla ricerca della coppia con esposizioni disgiunte. Le effemeridi Astropy sono calcolate a metà esposizione, nella posizione approssimata del sito di Palomar e senza rifrazione. Si usano altezza geometrica, separazione dal puntamento e i metadati ZTF MOONILLF e MOONESB.

| Posa o controllo | Fondo del log, DN | Altezza Luna | Separazione Luna-campo | Altezza Sole |
| --- | ---: | ---: | ---: | ---: |
| 22 giugno 2018 | 571,57 | +24,66° | 67,23° | −32,09° |
| 31 luglio 2018 | 1095,50 | +17,45° | 75,70° | −33,69° |
| 19 maggio 2018 | 197,40 | −35,26° | 157,55° | −23,29° |

Tutte le undici pose hanno il Sole sotto −18°. Aggregando prima per notte, il fondo mediano è 571,57 DN nelle cinque notti con Luna sopra l'orizzonte e 314,84 DN nelle quattro con Luna sotto. Il 31 luglio contribuisce con la mediana delle sue tre pose. Il valore di archivio MOONESB è zero in tutte le pose, incluse quelle con Luna geometricamente sopra l'orizzonte. Per queste pose il valore zero del campo non certifica l'assenza di luce lunare.

La geometria è coerente con un contributo lunare ai due fondi più alti già selezionati. Le pose non costituiscono un campione casuale rispetto al fondo. Estinzione, aerosol, trasparenza, luce diffusa strumentale e risposta assoluta non sono misurati indipendentemente. Nessuna attribuzione causale o stima del contributo in DN viene promossa. Nessuna chiusura scientifica o prova nativa. [Documentazione delle colonne ZTF](https://irsa.ipac.caltech.edu/onlinehelp/ztf/ztf/results.html) · [Effemeridi Astropy](https://docs.astropy.org/en/stable/coordinates/solarsystem.html)

Per riprodurre da DSG-Shared, eseguire misura.py con il percorso di uscita. Le fonti sono vincolate per SHA-256 e la replica usa le effemeridi integrate con aggiornamenti IERS disattivati. Due esecuzioni hanno prodotto gli stessi byte.
