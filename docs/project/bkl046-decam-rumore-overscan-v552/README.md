# DECam S12 — effetto della sottrazione dell’overscan

BKL-046, asse NOISE_FLUX/1. Misura offline sulle stesse 15 coppie disgiunte di pose a tempo zero di v551, distribuite su tre notti, nelle due finestre centrali degli amplificatori A e B. Ogni differenza di coppia è divisa per la radice di 2. La correzione sottrae a ciascuna riga la mediana delle 50 colonne di overscan del relativo amplificatore.

| Apertura | Varianza ridotta | Variazione della varianza | Varianza corretta rispetto al modello di pixel indipendenti |
| --- | ---: | ---: | ---: |
| 4 × 4 | 5/30 | −72,4% a +16,0% | 1,12–5,00× |
| 8 × 8 | 8/30 | −89,4% a +20,0% | 1,32–7,93× |
| 16 × 16 | 17/30 | −96,7% a +17,6% | 1,75–12,34× |

I 30 confronti sono 15 coppie per due amplificatori. Gli esiti sono descrittivi e i due amplificatori condividono le esposizioni. La correlazione di Pearson fra le stime di riga ricavate dalle due metà contigue dell’overscan varia fra 0,013 e 0,838. La scomposizione della varianza osservata in varianza del grezzo, varianza del termine sottratto e covarianza concorda in tutte le 90 misure. Le 90 varianze corrette coincidono con v551 entro la tolleranza relativa di 10⁻¹⁰.

La variabilità delle due metà e il rumore residuo nelle aperture richiedono un’ulteriore verifica su dati indipendenti. Queste pose vincolano il comportamento del bias per S12. Restano da qualificare la misura del rumore di lettura e l’incertezza fotometrica delle esposizioni scientifiche. La prova non avvia PixInsight e non chiude l’asse.

Il rapporto è stato ricostruito due volte con output identico. SHA-256 di `riscontro.json` `45b589e530476b8ebbd26903d9082f258bcfd962782f34e76264920571c33700`.
