# BKL-046 — Trasferimento DECam e SkyMapper con MAGZERO v402

Si conserva ogni coppia donatrice e ogni stella di verifica di v401. Alla correzione mediana donatrice per banda si aggiunge MAGZERO della posa bersaglio meno la mediana dei MAGZERO donatori. Le coppie sono identificate tramite entrambi gli EXPNUM. Tutti gli header registrano 90 s.

| Campo ed esposizione g | Donatori | RMS g | RMS r | RMS g−r |
| --- | --- | --- | --- | --- |
| NGC1291 514178 | Stesso campo | 1,193 / 0,036 / 0,061 | 0,058 / 0,098 / 0,145 | 1,140 / 0,108 / 0,109 |
| NGC1291 704234 | Stesso campo | 1,147 / 0,074 / 0,336 | 0,064 / 0,074 / 0,319 | 1,202 / 0,053 / 0,056 |
| NGC1291 791385 | Stesso campo | 1,175 / 0,046 / 0,204 | 0,039 / 0,058 / 0,254 | 1,152 / 0,094 / 0,085 |
| NGC1291 514178 | Altro campo | 1,193 / 1,479 / 0,140 | 0,058 / 0,175 / 0,030 | 1,140 / 1,306 / 0,127 |
| NGC1291 704234 | Altro campo | 1,147 / 1,432 / 0,121 | 0,064 / 0,073 / 0,289 | 1,202 / 1,368 / 0,176 |
| NGC1291 791385 | Altro campo | 1,175 / 1,461 / 0,234 | 0,039 / 0,147 / 0,100 | 1,152 / 1,318 / 0,150 |
| NGC253 570482 | Altro campo | 0,258 / 1,461 / 0,143 | 0,090 / 0,086 / 0,101 | 0,217 / 1,398 / 0,241 |
| NGC253 570482 | Stesso campo | Donatori assenti | — | — |

Ogni cella indica RMS grezzo, trasferimento v401, trasferimento con MAGZERO, in magnitudini. Con donatori dell'altro campo MAGZERO recupera g per quattro coppie su quattro rispetto al grezzo e il colore solo per le tre coppie NGC1291. In r migliora solo una coppia rispetto al grezzo. A parità di campo MAGZERO peggiora g e r in tutte le coppie rispetto a v401. È un confronto esplorativo scelto dopo avere osservato v396 e v401. Gli stessi due campi e lo stesso catalogo limitano l'interpretazione. Restano da verificare la causa e il comportamento su esposizioni indipendenti.

La replica è identica byte per byte. Analisi offline, zero chiusure scientifiche.
