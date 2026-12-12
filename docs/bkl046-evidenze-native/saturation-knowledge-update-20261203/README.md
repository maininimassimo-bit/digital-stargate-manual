# BKL-046 — Aggiornamento di conoscenza sulla saturazione

Aggiornamento alla conoscenza v1.146. Il manifest lega le conclusioni ai rapporti e alle impronte verificate. Tutti e quattro i criteri rimangono aperti.

| Evidenza | Riscontro | Verifica ancora necessaria |
| --- | --- | --- |
| SATURATION_BLEND/1 | I FITS reali mostrano contributi al limite digitale. La rilettura RGB ne verifica la provenienza entro il modello controllato. | Limite fisico, incertezza e riproduzione nativa. |
| SATURATION_BLEND/2 | Nei controlli subpixel il filtro può perdere compagni. Undici coppie osservate in entrambe le esposizioni danno controlli positivi, riconosciuti tutti nei dati originali e dieci su undici in entrambe le visite dopo il troncamento al 55%. | Stima sui casi irrisolti, controlli con rumore osservato e prova in PixInsight. |
| SATURATION_BLEND/3 | Su 15 pose M8/M20, la scala controllata ha prodotto 1.460 campioni blu al limite senza contributore CFA al limite. Sei FITS e il verificatore XISF sono pronti. | Uscite effettive di Debayer e normalizzazione PixInsight. |
| SATURATION_BLEND/4 | La riparazione rigida migliora il nucleo in 4 stelle su 4 in CAL-9560 e lo peggiora in 42 su 58 nel trasferimento GO-9433. La replica R4 collega ticket, processo, misura e rilascio. | Riproduzione nativa, vincoli del firmatario, controlli su strutture estese. |

Il confronto fra campioni non identifica un effetto causale del filtro o della visita. I tassi dei controlli non misurano la completezza astronomica. Per CAL-9560 la replica grafica usa un testimone WinForms e metriche già raccolte. Il bootstrap MARS v507 richiede accesso elevato prima che si possa proseguire con la prenotazione trattenuta e chiedere una nuova ammissione canonica.
