# BKL-046 · Trasferimento della preferenza regionale fra kernel CFA

Il confronto rilegge i risultati a raggio stellare confrontabile di M8–M20 e IC 1805. Accoppia le righe per quadrante, tipo di selezione, parità CFA e indice di calibrazione. Gli indici collegano le configurazioni nei rapporti e non attestano una calibrazione fisica uguale fra campi. Confronta il rapporto fra dispersione bilineare e dispersione dei depositi filtrati, conservando il requisito sul raggio RMS per ciascun campo.

| Nucleo | Deposito filtrato | Inversioni di preferenza su 32 confronti regionali | Inversioni con margine del 2% in entrambi i campi |
| --- | --- | ---: | ---: |
| 3 × 3 | 1 px | 15 | 6 |
| 3 × 3 | 0,7 px | 10 | 7 |
| 5 × 5 | 1 px | 15 | 7 |
| 5 × 5 | 0,7 px | 14 | 8 |

Il margine del 2% usa l’intervallo simmetrico in rapporto fra 1/1,02 e 1,02. Le inversioni si contano solo quando i due campi indicano preferenze opposte fuori da quell’intervallo. Il rapporto conserva anche le omissioni per quadrante, l’aggregato e il margine all’1%. Le finestre, le parità e le calibrazioni riusano le stesse pose all’interno del campo. I conteggi non sono prove indipendenti né stabiliscono l’equivalenza delle PSF.

La scelta regionale del kernel non risulta trasferibile in modo uniforme nei due campioni. Su IC 1805 restano da qualificare la registrazione e i dark-flat abbinati. Nessuna prova PixInsight è stata eseguita.

Due esecuzioni hanno prodotto lo stesso rapporto. Passare a verifica.py la radice dell’archivio coordinatore e un percorso JSON nuovo. Il calcolo verifica le impronte delle due sorgenti e conserva le righe fuori margine e quelle inconcludenti.

- [Confronto regionale M8–M20](../../bkl046-evidenze-native/cfa-m8-m20-risoluzione-regioni-20261203/README.md)
- [Trasferimento a IC 1805](../../bkl046-evidenze-native/cfa-ic1805-risoluzione-trasferita-20261203/README.md)
