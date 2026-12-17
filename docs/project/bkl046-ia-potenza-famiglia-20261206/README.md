# Scenario di potenza congiunta per 70 endpoint IA

Il calcolo riprende lo scenario illustrativo di 70 endpoint, soglia di rischio 1% e alfa unilaterale 0,05/70 per endpoint. Per ciascun numero massimo di eventi cerca la minima quota che rispetta la coda binomiale al rischio limite. I candidati finali e il confine con una unità in meno sono verificati con aritmetica esatta. La tabella indica unità indipendenti entro ciascun endpoint.

| Rischio effettivo ipotizzato | Almeno 80% per singolo endpoint | Almeno 80% che passino tutti, se indipendenti | Almeno 80% per tutti, con limite di unione |
| --- | ---: | ---: | ---: |
| 0,10% | 1.159 | 1.849 | 2.007 |
| 0,25% | 1.849 | 3.591 | 3.591 |
| 0,50% | 5.046 | 10.199 | 10.318 |

L'ultima colonna non richiede indipendenza fra endpoint, ma richiede il modello binomiale e unità indipendenti entro ciascun endpoint. La colonna intermedia usa il prodotto delle potenze marginali. Una quota per endpoint non stabilisce il numero totale di unità distinte nell'intero disegno. Restano da congelare endpoint, provenienza e riuso ammesso delle unità, regole per esiti mancanti e requisiti Owner. Le unità confermative accertate rimangono zero.

Per riprodurre usare il fascicolo del disegno a campione fisso, Python 3.12.14 e SciPy 1.16.3. Passare alla riga di comando la radice dei dossier e un file di uscita nuovo. Due esecuzioni hanno prodotto lo stesso SHA-256 c6958ea6d8a1f50e65d926c4f6c99c4c72d2a71ac5f7a01af82c9b232d77a57f.
