# BKL-046 · Controllo a soglie fisse tra due epoche della Grande Nube di Magellano

Ho preso la prima posa F606W GO-11444 del 2009 come riferimento e tutte le cinque pose F606W GO-17905 del 2026 del medesimo campo. Gli ingressi sono verificati per identità FITS e SHA-256. Le epoche distano circa 17,2 anni e l'orientazione cambia di circa 45°. Il confronto usa gli stessi criteri di ancore, DQ, qualità Gaia e trasporto per epoca del protocollo v139. [Programma HST 17905](https://www.stsci.edu/hst-program-info/visits/?program=17905)

| Esito a soglie fissate | Confronti |
|---|---:|
| Accettati | 0 |
| Astensione per meno di 20 coppie tra le ancore | 19 |
| Astensione per scarto P90 sulle ancore | 1 |

Il confronto con 20 coppie di ancore ha P90 pari a 2,050 px sulle ancore omesse dal fit. Un'altra cella ha 20 coppie di verifica, 15 coppie di ancore e P90 di verifica 7×7 pari a 1,055 px. La prova esplorativa con otto coppie minime non cambia l'esito di accettazione. Nessuna cella supporta l'uso operativo del centratore con i criteri congelati.

Sulla finestra 7×7, nel 2026 ci sono 5.222 occorrenze respinte dal controllo DQ/ERR. Il bit 16 è presente in 4.573, il bit 1024 in 929 e il bit 256 in 746. I flag possono coesistere. I valori descrivono le pose, la loro copertura e la calibrazione d'archivio. Non attribuiscono da soli le differenze all'evoluzione del rivelatore o all'astrometria Gaia. [Significato dei flag UVIS](https://hst-docs.stsci.edu/wfc3dhb/chapter-3-wfc3-data-calibration/3-2-uvis-data-calibration-steps)

Questo risultato documenta la mancata trasferibilità del protocollo nel perimetro provato. Resta da verificare un trattamento dei pixel difettosi con controllo indipendente delle associazioni. Il replay è identico byte per byte. Zero prove PixInsight e zero chiusure scientifiche.
