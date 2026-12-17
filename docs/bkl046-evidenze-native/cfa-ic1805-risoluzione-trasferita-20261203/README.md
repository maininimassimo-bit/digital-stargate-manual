# BKL-046 · Trasferimento del confronto CFA da M8–M20 a IC 1805

Il programma rilegge l’archivio raw e ricostruisce le due metà di IC 1805. Importa dal rapporto M8–M20 le larghezze gaussiane 0,70 e 0,75 px e non ottimizza nuovamente su IC 1805. Riproduce esattamente il rapporto IC 1805, che in precedenza aveva selezionato gli stessi valori. Nei confronti di verifica per regione e omissione lo scarto assoluto al P90 del raggio RMS non supera lo 0,35%.

| Nucleo | Deposito filtrato | Bilineare con dispersione maggiore, su 32 confronti regionali |
| --- | --- | ---: |
| 3 × 3 | 1 px | 11 |
| 3 × 3 | 0,7 px | 10 |
| 5 × 5 | 1 px | 9 |
| 5 × 5 | 0,7 px | 12 |

Il secondo campo conferma che il confronto a raggio stellare simile dipende dalla regione e dal metodo. Le due calibrazioni e le finestre condividono le pose di IC 1805. La registrazione resta fuori soglia e mancano dark-flat abbinati. Raggio RMS e PSF completa sono requisiti distinti. Nessun avvio PixInsight o chiusura scientifica.

Per riprodurre usare verifica.py con i dossier IC 1805 del confronto originale, dell’archivio raw, delle stelle, della registrazione e della copertura, il programma condiviso di interpolazione, il percorso rawpy, la directory delle DLL Visual C++ x64, le dipendenze Python, la ricevuta M8–M20 e un nuovo output. Su DSG-Shared sono state usate le DLL di runtime già presenti nella directory bin di PixInsight, caricate da Python. [Confronto regionale M8–M20](../cfa-m8-m20-risoluzione-regioni-20261203/README.md)
