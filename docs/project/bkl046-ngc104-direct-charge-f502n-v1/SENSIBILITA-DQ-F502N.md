# BKL-046 · Limite del supporto F502N dopo il controllo DQ 4096

La verifica riproduce esattamente i 38 candidati e l'astrometria del controllo F502N di GO‑17979, visita 06. Mantiene l'apertura da 12 pixel, il supporto minimo del 97% e l'obbligo di includere integralmente il nucleo e la scia. Il solo flag DQ 4096 è escluso in memoria prima dai riferimenti brevi e poi da tutte e quattro le pose. Le immagini originali sono lette senza modifiche.

| Configurazione | Supporto insufficiente | Centri brevi non verificati | Miglior supporto | Misure ammesse |
| --- | ---: | ---: | ---: | ---: |
| DQ d'archivio | 28 | 10 | 416/441 | 0 |
| DQ 4096 escluso solo dalle brevi | 28 | 10 | 427/441 | 0 |
| DQ 4096 escluso da tutte le pose | 28 | 10 | 428/441 | 0 |

Due casi nella terza riga raggiungono il minimo numerico di 428 pixel. Entrambi restano esclusi per supporto incompleto del nucleo o della scia. Tra i pixel esclusi ricorrono anche DQ 16, 128 e 1024. I conteggi sono per candidato, posa e bit e possono includere lo stesso pixel più volte. La sola revisione del flag 4096 non rimuove il blocco del campione F502N. Per questo campione serve una diversa copertura del rivelatore o un nuovo controllo qualificato.

La riesecuzione ha riprodotto integralmente il rapporto. Nessuna chiusura scientifica è attribuita.

[Definizioni dei flag ACS](https://www.stsci.edu/hst/instrumentation/acs/data-analysis/dq-flag-definitions)
