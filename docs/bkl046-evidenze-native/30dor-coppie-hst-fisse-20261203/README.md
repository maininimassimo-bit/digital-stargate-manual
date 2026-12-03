# BKL-046 · Contrasto con coppie fisse HST a 30 Doradus

Si rigioca esattamente la verifica di copertura e si conservano tutte le 16 coppie fisse ottenute abbinando una posa per gruppo HST. Per ogni posa si usano i punti validi dei due chip, senza sovrapposizioni nel campione. Il contrasto usa la mediana dell’anello e gli stessi pixel nelle due pose HST e nelle due tessere DeMCELS. Le quattro larghezze e le 12 aperture producono 768 valutazioni, compresi i rifiuti.

| Sfocatura nominale | Valutazioni coppia–apertura valide | Aperture distinte |
| --- | ---: | ---: |
| 0″ | 120 | 8 |
| 1,5″ | 20 | 2 |
| 2,5″ | 16 | 1 |
| 3,5″ | 0 | 0 |

Al centro MUSE (160,288) con raggio 5″ e sfocatura di 2,5″, tutte e 16 le coppie danno contrasto negativo per entrambe le pose HST e positivo per entrambe le tessere DeMCELS. A 3,5″ il conteggio precedente basato su pose variabili per pixel ammetteva un’apertura, mentre nessuna coppia fissa supera la soglia.

Le coppie riutilizzano le stesse otto pose del programma 11360 e le stesse due tessere. La concordanza documenta sensibilità alla scelta della posa sullo stesso cielo e non è una replica indipendente. La sfocatura è nominale e il confronto lascia aperti PSF comune e calibrazione assoluta. Nessuna prova PixInsight è stata eseguita.

Per riprodurre usare verifica.py con gli argomenti del confronto delle aperture e un nuovo output. [Copertura dei gruppi HST](../30dor-copertura-due-gruppi-hst-20261203/README.md)
