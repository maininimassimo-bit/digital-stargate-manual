# BKL-046 · 30 Dor, trasferimento delle posizioni MUSE QC verso H-alfa

Le posizioni vengono fissate dagli abbinamenti QC a circa 6975 Å e trasferite con il WCS alle due bande laterali di H-alfa. La stessa stima del nucleo gaussiano viene ripetuta sul piano QC e sulle bande blu, rossa e sulla loro media. Per contare una sorgente si richiede che entrambe le esposizioni superino i criteri di fit e il rapporto minimo di otto fra picco e dispersione locale, con entrambe le convenzioni di origine pixel. [Abbinamenti e provenienza dei cubi](../bkl046-30dor-muse-psf-qc-provenienza-20261204/README.md)

| Coppia e raggio | Sorgenti inizialmente appaiate | Accettate sul piano QC e nel continuo vicino a H-alfa | Variazione mediana FWHM nel continuo |
| --- | ---: | ---: | ---: |
| A818/A785, 13″ | 6 | 3 | −0,057″ |
| A818/A785, 30″ | 12 | 6 | −0,060″ |
| C003/C037, 13″ | 1 | 0 | Indefinita |
| C003/C037, 30″ | 2 | 0 | Indefinita |

Per le tre misure locali della coppia A, le larghezze nel continuo medio sono 0,870–0,903″ in A818 e 0,801–0,846″ in A785, espresse con origine pixel 0. Tutte e tre superano i criteri anche trattando separatamente la banda blu e quella rossa. La coppia C fornisce sette confronti nell'insieme dei ritagli disponibili, tutti oltre 30″ dal centro. Il campione locale è quindi sufficiente per documentare il segno del confronto A nei nuclei misurati, mentre il confronto locale C resta aperto. Il risultato riguarda i nuclei nel continuo e lascia da verificare la PSF dell'emissione di riga e del prodotto DeMCELS sottratto.

Due esecuzioni hanno prodotto lo stesso rapporto su H. Il verificatore accetta nell'ordine un nuovo percorso JSON di uscita, la radice dell'archivio coordinatore e i percorsi dei pacchetti Astropy/NumPy e SciPy. Nessun avvio PixInsight e nessuna chiusura scientifica.
