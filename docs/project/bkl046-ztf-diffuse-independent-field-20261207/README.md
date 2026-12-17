# BKL-046 · Maschera del fondo verificata su un campo indipendente nel Cigno

Il campo ZTF 768, CCD 2 Q4, in banda r è indipendente dai campi Orione e M20 usati per sviluppare la regola. La selezione è stata congelata sui metadati pubblici prima di leggere i pixel. Si è scelto il gruppo con più date distinte tra i risultati eleggibili e si sono fissate le prime quattro notti con separazione di almeno 14 giorni. Le date sono 1, 15 e 30 luglio e 14 agosto 2018. Il servizio di ritaglio ha restituito HTTP 503 per quattro prodotti. Sono stati recuperati gli stessi prodotti integrali e i ritagli locali sono stati verificati contro la WCS del prodotto accoppiato in cinque posizioni. Le otto immagini e maschere risultanti sono vincolate per SHA-256 nel manifesto. [Metadati ZTF/IPAC](https://irsa.ipac.caltech.edu/docs/program_interface/ztf_metadata.html)

Il test conserva la stessa regola a parametri fissi e gli stessi tipi di iniezioni pixel. La maschera usa le intensità delle altre tre notti. Il supporto DQ è comune alle quattro. Le celle comuni sono 623. La tabella usa il filamento con sigma trasversale di 160 px.

| Posizione e picco | Copertura del profilo | Flusso conservato senza maschera | Maschera dalle altre notti |
| --- | ---: | ---: | ---: |
| Centro, 4 DN | 92,2% | 85,72–85,76% | 86,55–95,29% |
| Centro, 16 DN | 92,2% | 85,73–85,74% | 96,93–98,29% |
| Lato basso X, 4 DN | 62,6% | 77,47–77,52% | 66,10–77,45% |
| Lato basso X, 16 DN | 62,6% | 77,47–77,50% | 90,06–93,19% |

La prova indipendente riproduce il peggioramento della risposta dei filamenti deboli vicino al limite osservato in Orione. A 4 DN nessuna cella dell'apertura di bordo viene protetta, mentre la maschera può cambiare altrove e alterare la sottrazione del fondo. La maschera migliora i casi centrali e i casi di bordo da 16 DN qui esaminati. I risultati si riferiscono a un campo di verifica e a morfologie iniettate congelate. Restano aperte la generalizzazione scientifica e la prova nativa.

Riproduzione con Python 3.12. Passare a `verifica.py` questa directory con gli ingressi, la precedente acquisizione a quattro notti, il precedente banco fondo-guadagno, il runtime scientifico, il banco di iniezioni pixel, il banco della maschera e un nuovo percorso JSON. I file FITS e i dati di acquisizione sono archiviati con il rapporto. Due esecuzioni hanno prodotto lo stesso SHA-256 c51bddaf9489059b5bb5e4fd68ed6b3ca7190359063e44b9090026a0168d981c. PixInsight è rimasto chiuso.
