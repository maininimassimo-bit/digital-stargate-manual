# BKL-046 — Effetto della covarianza incrociata BP–RP

Il verificatore riparte dai coefficienti DR3, dalla griglia e dalle matrici archiviate. Propaga separatamente BP e RP sul caso storico da 343 campioni. La somma delle due covarianze riproduce la matrice condizionale archiviata con scarto relativo di Frobenius pari a 5,19 × 10⁻¹⁷. Le sei integrazioni rettangolari storiche sono riprodotte con un integratore indipendente per funzioni lineari a tratti, con peso proporzionale alla lunghezza d'onda.

| Controllo | Quota BP della varianza condizionale | Intervallo del sigma rispetto all'ipotesi di covarianza incrociata nulla |
| --- | ---: | ---: |
| 500,7 nm, larghezze 3 e 9 nm | 100% | 1,000–1,000 |
| 656,3 e 672,4 nm, larghezze 3 e 9 nm | 0% | 1,000–1,000 |
| Controllo nella sovrapposizione a 639 nm, larghezza 9 nm | 30,3% | 0,284–1,385 |
| Logaritmo del rapporto 500,7/656,3 nm, larghezza 9 nm, approssimazione al primo ordine | 70,6% | 0,298–1,382 |

Gli intervalli derivano dal limite di Cauchy–Schwarz applicato alle due proiezioni scalari. Descrivono il margine algebrico compatibile con le varianze marginali, senza stimare la correlazione BP–RP o un intervallo di confidenza. Un passband storico singolo ricade interamente in una delle due bande, mentre il rapporto fra due passband può dipendere dalla covarianza incrociata. Il controllo usa una sorgente e risposte rettangolari ideali. Rimangono da provare le risposte degli strumenti, le sistematiche, il trasferimento in PixInsight e la validazione astrofisica indipendente.

Per riprodurre usare verifica.py con Python e NumPy 2.3.5 e indicare la directory dei quattro ingressi fissati nel riscontro. Due ripetizioni hanno restituito lo stesso JSON.