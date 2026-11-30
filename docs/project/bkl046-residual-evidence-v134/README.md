# BKL-046 · Sensibilità della registrazione alle ancore in 47 Tucanae

La prova riproduce le traslazioni mediane e i fit affini sulle stesse ancore Gaia delle due pose F606W. Per ogni combinazione di posa, chip e scala, 256 ricampionamenti con reinserimento di blocchi occupati producono una nuova stima. Il P90 della variazione di ciascuna previsione rispetto al fit completo si calcola sulle 256 repliche. Tutte le 1.048 occorrenze di verifica restano escluse dalla stima.

| Posa | Chip | Mediana del P90 affine, blocchi 512 / 1024 px | Mediana del P90 traslazione, 512 / 1024 px |
|---|---|---:|---:|
| 35 s | UVIS1 | 0,055 / 0,051 px | 0,026 / 0,025 px |
| 35 s | UVIS2 | 0,032 / 0,039 px | 0,017 / 0,023 px |
| 350 s | UVIS1 | 0,062 / 0,076 px | 0,044 / 0,051 px |
| 350 s | UVIS2 | 0,054 / 0,060 px | 0,035 / 0,044 px |

Un controllo separato esclude le ancore del blocco che contiene la stella di verifica. Il P90 degli scarti affini rimane tra 0,368 e 0,488 px. Sulle stesse stelle la variazione rispetto al fit ordinario resta inferiore a 0,01 px in tutte le celle. Il conteggio conserva copertura, scale, blocchi e diagnostica per ogni stella.

Le pose condividono il puntamento e la WCS di archivio. Il ricampionamento verifica quanto la previsione varia scegliendo ancore diverse. Non ricostruisce la covarianza completa né autorizza a sommare in quadratura questo termine, la covarianza Gaia e il rumore ERR. Rimane necessaria una verifica su geometria indipendente. Il replay è identico byte per byte. Zero prove PixInsight e zero chiusure scientifiche.
