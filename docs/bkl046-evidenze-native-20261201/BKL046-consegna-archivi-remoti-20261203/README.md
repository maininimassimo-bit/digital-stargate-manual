# BKL-046 · Ricerca degli originali residui negli archivi già pubblicati

I 35 originali ancora da consegnare sono stati cercati per dimensione e SHA-256 in 30 archivi Git distinti del ramo di consegna e del ramo predefinito. Il controllo ha riletto i blob dal repository pubblico e ha aperto anche i contenitori annidati. Ha inoltre scaricato e verificato i due artefatti GitHub Pages osservati come disponibili, includendo i rispettivi TAR interni. Nessuno dei 35 originali è stato trovato nei contenitori verificati.

La paginazione di Actions ha restituito 4.447 identificativi unici a fronte di 4.451 dichiarati. Fra le voci osservate non sono emersi nomi specifici della consegna. L'analisi dei contenuti Actions copre soltanto i due artefatti Pages identificati nel riscontro. Restano aperti gli artefatti scaduti o mancanti dall'inventario osservato, gli altri riferimenti Git e i depositi esterni. Gli originali rimangono nella capsula fisica. La consegna integrale da GitHub resta aperta. Zero chiusure scientifiche.

Il controllo è riproducibile con Python, GitHub CLI, la capsula dei 708 originali e un nuovo percorso `--output`. L'inventario Actions è dinamico. La ricevuta fissa le identità e le impronte delle copie effettivamente ispezionate. [API GitHub degli artefatti](https://docs.github.com/en/rest/actions/artifacts)
