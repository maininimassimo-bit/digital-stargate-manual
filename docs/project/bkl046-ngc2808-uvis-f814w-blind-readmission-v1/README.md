# BKL-046 — Riammissione sull'intero detector e fotometria d'apertura

Su NGC 2808, le due varianti sono state costruite su tutti i pixel eleggibili delle due pose, senza le coordinate delle iniezioni. Le decisioni della gemella usano sempre le maschere DQ256 ricalcolate originali, così una riammissione non può innescarne altre. Rilevamento e misura precedono l'abbinamento alle iniezioni. L'estrazione con DQ256 ricalcolata riproduce esattamente i rilevamenti e le misure del controllo precedente.

| Maschera | Pixel riammessi su 104.936 eleggibili | Coppie persistenti entro il 5% | Iniezioni transitorie con residuo positivo |
| --- | ---: | ---: | ---: |
| DQ256 ricalcolata | 0 | 35/59 | 3/59 |
| Pixel gemello più vicino | 102.307 | 43/59 | 42/59 |
| Quattro pixel gemelli | 98.526 | 42/59 | 40/59 |

Le varianti aggiungono rispettivamente otto e sette coppie persistenti. Nessuna delle 35 coppie iniziali esce dalla soglia. Allo stesso tempo, le varianti riaprono quasi tutti i pixel eleggibili e aumentano da 3 a 42 o 40 i residui transitori misurabili.

Questo confronto cambia il perimetro della regola rispetto al test limitato al centro noto delle iniezioni. Misura l'effetto nell'intero campo, prima di scegliere aperture. La sottrazione usa ancora la scena d'archivio della stessa posa. I risultati valgono per questa coppia di immagini e queste iniezioni. Le maschere sperimentali sono differenze binarie archiviate, senza scrittura sulle immagini originali o sulle maschere di produzione. Zero chiusure scientifiche.
