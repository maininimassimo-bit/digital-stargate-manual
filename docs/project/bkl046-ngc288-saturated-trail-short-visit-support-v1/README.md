# BKL-046 — Scie ripetute e riferimenti brevi NGC288

Si usano le visite ACS10775 AB e AD, a 23,12 giorni di distanza, con i due FLC da 10 s e la prima posa da 130 s di ciascuna visita. L'adattamento affine su stelle Gaia con nucleo non flaggato è verificato in tasselli esclusi dalla stima. Tutti gli otto chip superano il limite di 0,75 px al P90. I residui P90 variano da 0,360 a 0,406 px.

Le pose lunghe hanno rispettivamente 123 e 130 scie con estensione verticale di almeno cinque pixel. Dopo avere escluso componenti con flag misti, 25 e 28 scie sono associate a una sorgente Gaia. L'intersezione senza ambiguità fra le due pose contiene 12 sorgenti.

Per ciascuna sorgente sono state misurate entrambe le pose brevi. Nei 24 riquadri non sono stati trovati flag full well o ADC entro 3 px. Tutti i 24 massimi hanno valore DQ 4096 e non passano il controllo sul nucleo. La sola copertura al 97% farebbe passare 21 riquadri, con lo stesso flag al picco. Nessuna sorgente ha due riferimenti brevi ammissibili sotto il protocollo. I criteri non vengono modificati.

La ripetizione della posizione Gaia rende utile un controllo separato del rifiuto AstroDrizzle, ma non verifica la qualità del flusso. La prova non usa i pixel respinti per ricostruire il flusso e non qualifica il recupero della scia. Nessun avvio nativo o chiusura scientifica.

La replica legge i quattro FLC e il catalogo Gaia archiviati su H:. Rilettori e soglie di registrazione provengono dai dossier fissati per SHA-256. [Selezione delle visite](https://github.com/maininimassimo-bit/digital-stargate-manual/tree/451d209451bb24949eb9c2812adb64ec19061591/docs/project/bkl046-acs10775-multivisit-reference-overlap-v1) · [Definizione DQ 4096](https://hst-docs.stsci.edu/acsdhb/chapter-3-acs-calibration-pipeline/3-4-calacs-processing-steps)
