# BKL-046 · Verifica fotometrica F656N su UVIS1 in NGC 6440

Sono state valutate tutte le sei coppie che superano il requisito di supporto sullo stesso chip. Il protocollo riusa la stima dai ritagli Gaia, le maschere DQ, l'apertura frazionaria, la suddivisione spaziale e i tagli numerici della pipeline di riferimento. I profili Gauss e Moffat sono stimati separatamente per posa. La mappa UVIS1 STScI è applicata a SCI ed ERR secondo gli offset del rivelatore e conservata su H: con SHA-256 308c90ce013750b1857450386e2002a092d3d69342351e3fa80e4115ee5d62cc. [Mappe di area per pixel STScI](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/pixel-area-maps)

| Coppia | Stelle di profilo / zero point | Fascia nominale Gauss | Fascia nominale Moffat |
| --- | ---: | ---: | ---: |
| icaj04upq / icaj05cqq | 24 / 24 | 17/21 | 15/21 |
| icaj04uuq / icaj05cqq | 20 / 20 | 19/24 | 20/24 |
| icaj11omq / icaj12j0q | 26 / 22 | 20/22 | 19/22 |
| icaj12j0q / icaj13u4q | 28 / 29 | 18/24 | 19/24 |
| icaj12j5q / icaj13u4q | 26 / 25 | 15/20 | 16/20 |
| icaj13u4q / icaj14bwq | 27 / 21 | 16/20 | 15/20 |

Le sei coppie producono rapporti di flusso sulle stelle con ritagli integri in entrambe le immagini e raggiungono il minimo fotometrico fissato. Le fasce nominali includono dal 71,4% al 90,9% delle stelle per coppia e modello. Le quote sono descrittive, perché alcune coppie condividono esposizioni o sorgenti. Nessuna categoria con maschera raggiunge 20 stelle per coppia e modello. Il trasferimento delle fasce calibrate da 30 Dor, la loro precisione e il caso dei pixel mascherati restano da verificare.

- [Selezione congelata sui due chip](../bkl046-f656n-ngc6440-coorte-due-chip-20261205/README.md)

SHA-256 del rapporto **33df3dcbfebb092e7ca5e9585586d70defbb5f3c7407669e2d8754d2ef823edb**.
