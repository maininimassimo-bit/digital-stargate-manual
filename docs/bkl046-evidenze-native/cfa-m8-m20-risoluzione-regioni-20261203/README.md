# BKL-046 · Dispersione regionale CFA a raggio stellare confrontabile

Lo script rilegge gli ZIP raw e di calibrazione verificati per SHA-256, ricostruisce le due metà e riproduce esattamente il rapporto storico. Conserva le larghezze originali dei filtri dei depositi da 1 e 0,7 pixel, stimate sulle stelle del gruppo di sviluppo. Le sole stelle del gruppo di verifica sono ripartite nelle regioni del sensore usate nel confronto precedente. Il programma misura soltanto su finestre condivise da tutti i metodi e controlla i criteri storici sul raggio RMS stellare per ogni regione o omissione.

| Nucleo | Deposito filtrato | Bilineare con dispersione maggiore, su 32 confronti regionali |
| --- | --- | ---: |
| 3 × 3 | 1 px | 12 |
| 3 × 3 | 0,7 px | 6 |
| 5 × 5 | 1 px | 14 |
| 5 × 5 | 0,7 px | 12 |

Tutti questi confronti soddisfano i criteri sul raggio. Si conferma che il vantaggio visto sul campo aggregato dipende dalla regione e dal metodo quando si confronta a raggio stellare simile. Le due calibrazioni e le finestre condividono le pose. Il criterio sul raggio RMS non stabilisce equivalenza della PSF completa e la replica indipendente resta aperta. Nessuna prova PixInsight è stata eseguita.

Per riprodurre usare verifica.py con la cartella della misura a raggio confrontabile, la cartella dei calibratori archiviati, quella dei light, le cartelle dei rapporti sulle stelle e sulla geometria, il runtime Python e un nuovo output. [Confronto regionale senza equalizzazione](../cfa-m8-m20-rumore-regioni-20261203/README.md)
