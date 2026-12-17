# BKL-046 — DECam e SkyMapper DR4, coorte estesa v400

Le query TAP archiviate intersecano le aree utili dei CCD per coppia di filtri e mantengono i tagli fotometrici e di isolamento del protocollo. Le maschere DQ, il margine e l'apertura fissa vengono verificati sui FITS. Le precedenti sorgenti di calibrazione e di verifica sono escluse dalla nuova stima.

Sono disponibili 4 nuove stelle per NGC1291 e 13 per NGC253. Il confronto usa rispettivamente 3 e 4 stelle già riservate alla verifica.

| Campo | Esposizione g | RMS in g prima / dopo (mag) | RMS in r prima / dopo (mag) | RMS g−r prima / dopo (mag) |
| --- | --- | --- | --- | --- |
| NGC1291 | 514178 | 1,193 / 0,044 | 0,058 / 0,034 | 1,140 / 0,077 |
| NGC1291 | 704234 | 1,147 / 0,029 | 0,064 / 0,041 | 1,202 / 0,067 |
| NGC1291 | 791385 | 1,175 / 0,059 | 0,039 / 0,042 | 1,152 / 0,097 |
| NGC253 | 570482 | 0,258 / 0,094 | 0,090 / 0,072 | 0,217 / 0,132 |

Gli offset mediani per esposizione riducono l'RMS g e g−r su tutte e quattro le coppie. In r l'RMS aumenta di circa 0,003 mag per 791385. La verifica riguarda sorgenti distinte nelle stesse esposizioni. La trasferibilità a esposizioni o campi diversi rimane da misurare.

La replica dai VOT archiviati riproduce esattamente il JSON del riscontro. Analisi offline, zero chiusure scientifiche.
