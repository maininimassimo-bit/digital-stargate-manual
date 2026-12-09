# BKL-046 | Picchi senza riscontro nelle immagini ricomposte NGC288

Lo stesso banco ACS F606W ha riprodotto esattamente il confronto WCS qualificato. Il rilevatore è un massimo locale stretto sugli otto vicini comuni, con contrasto sopra 3 oppure 5 volte una scala robusta. La scala deriva dai residui fuori dal raccordo, dove le tre immagini coincidono. I picchi sono confrontati uno a uno con la posa breve riservata, entro un pixel, includendo un margine esterno alla fascia misurata. [Abbinamento bipartito SciPy](https://docs.scipy.org/doc/scipy/reference/generated/scipy.sparse.csgraph.maximum_bipartite_matching.html)

| Metodo | Picchi senza riscontro entro 3 pixel dalla scia | Coppie sorgente–posa con aumento mediano rispetto alla somma diretta |
| --- | ---: | ---: |
| Somma diretta | 0 | – |
| Raccordo Gaia | 10 | 2/11 |
| Raccordo sulle ali | 14 | 4/11 |

Entrambe le soglie danno gli stessi conteggi sui 40 confronti. Nessun picco della posa di riferimento supera la soglia nella fascia. I conteggi misurano il disaccordo con la posa riservata. Le guide e le immagini si ripetono e non permettono di stimare un tasso di falsi rilevamenti astronomici. La sensibilità alle sorgenti reali nella fascia, la verifica su un nuovo campo e la riproduzione nativa restano aperte.

Due esecuzioni hanno prodotto lo stesso JSON. Per riprodurre usare `OPENBLAS_NUM_THREADS=1` e Python `-I -S -B misura.py`, passando la cartella della ricomposizione WCS qualificata, il riscontro dei residui, il runtime scientifico, la cartella SciPy 1.16.3 e un percorso di uscita assente. [Diagnosi precedente sui residui](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/d1afe51e08233a1d28fe07aa27f9a22d64c23b0a)
