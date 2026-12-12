# BKL-046 — Scomposizione della differenza DECam e SkyMapper su NGC2207

Per le 303 stelle con spettri Gaia XP qualificati si è calcolata la magnitudine sintetica in ciascuna banda DECam e nella corrispondente banda SkyMapper nominale. La differenza fra DECam sintetico e SkyMapper DR4 osservato è scomposta esattamente nella differenza tra le bande sintetiche e nello scarto fra SkyMapper sintetico e osservato. Nessun termine è stato stimato dai residui DECam.

| Banda o colore | Scarto medio totale (mag) | Differenza sintetica tra bande (mag) | Residuo nel sistema SkyMapper (mag) |
| --- | ---: | ---: | ---: |
| g | +0,17951 | +0,16373 | +0,01579 |
| r | −0,05990 | −0,07436 | +0,01446 |
| g−r | +0,23941 | +0,23808 | +0,00133 |

La tabella usa la risposta DECam di riferimento. La variante senza atmosfera di riferimento produce lo stesso andamento. Il confronto indica che, su questo campione, la differenza di banda può spiegare gran parte dello scarto medio che aveva motivato la correzione in g. I risultati per CCD, le mediane e gli RMS sono nel rapporto verificato. La replica è identica.

Le risposte SkyMapper numeriche usate sono quelle nominali storiche già fissate in v393. La pubblicazione DR4 descrive una ricalibrazione delle bande e punti zero ancorati a Gaia XP. Il test quantifica la sensibilità a un modello e non identifica separatamente gli errori residui di risposta, PSF e catalogo. Non qualifica un modello universale, una calibrazione assoluta o la prova nativa. [Pubblicazione SkyMapper DR4](https://doi.org/10.1017/pasa.2024.53)
