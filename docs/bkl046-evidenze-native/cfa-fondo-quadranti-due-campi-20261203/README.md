# BKL-046 · Verifica del fondo su quadranti esclusi

Il replay conserva gli ingressi e le finestre comuni dei due campi. Per ogni profilo bilineare, stima mediana, media, media tagliata al 10% per coda e piano locale con tre quadranti dell’anello. Valuta il residuo sul quarto. Ripete per tutti i quadranti e ricalcola il flusso fra 6 e 8 pixel. Entrambi i replay riproducono il rispettivo rapporto di partenza.

| Campo | P90 del residuo mediano assoluto nel quadrante escluso, ADU | P90 dell’escursione della frazione d’ala, punti percentuali |
| --- | --- | --- |
| IC 1805, mediana / media / tagliata / piano | 7,25 / 12,06 / 9,46 / 22,44 | 0,75 / 1,11 / 0,90 / 1,50 |
| M8–M20, mediana / media / tagliata / piano | 34,11 / 81,12 / 48,06 / 135,55 | 1,38 / 11,07 / 2,37 / 17,45 |

Sono valutati 1.024 quadranti su 256 profili per IC 1805 e 872 quadranti su 218 profili per M8–M20. La mediana riduce gli scarti sui quadranti esclusi e l’instabilità della misura in entrambi i campi. La metrica misura il trasferimento dentro l’anello osservato. Cielo, sorgenti vicine e ali non sono indipendenti in quei pixel. Restano da verificare uno stimatore su fondo indipendente e la replica nativa.

Per riprodurre usare verifica.py con IC1805 o M8_M20 seguito dagli argomenti del replay originale del campo e da un nuovo percorso di output. [Separazione tra livello e pendenza](../cfa-fondo-ali-due-campi-20261203/README.md)
