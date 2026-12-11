# BKL-046 · Trasferimento spaziale della brillanza F660N in Orione

Il confronto usa le 676 aperture positive comuni e quattro blocchi separati dalle mediane delle coordinate cielo locali. I blocchi contengono 312, 31, 31 e 302 aperture. Ogni blocco è escluso dal fit usato per predirlo.

| Modello F660N | Blocchi in cui migliora rispetto all'identità | RMS rispetto alla mediana del blocco, prova principale |
|---|---:|---:|
| Identità | — | 6,88–53,76% |
| Guadagno spaziale | 3 su 4 | 8,27–23,20% |
| Offset spaziale | 4 su 4 | 2,44–14,21% |

Il modello con offset spaziale conserva il vantaggio su tutti e quattro i blocchi anche senza sfocatura e con pesi di durata. L'affine globale e l'offset costante peggiorano tutti e quattro i blocchi F660N. Il filtro di controllo F658N ha un RMS del confronto diretto da 0,16% a 1,47%. Il suo offset spaziale migliora due blocchi su quattro.

Lo spostamento X sul CCD varia fra 3.127 e 3.206 pixel e correla con le coordinate est e nord di 0,919 e 0,667. La capacità predittiva dell'offset spaziale indica un termine differenziale che varia nel campo. La stessa geometria rimane compatibile con cause legate al cielo o al rivelatore. Servono un'ulteriore posa che disaccoppi le coordinate o una calibrazione indipendente. I quattro blocchi appartengono alla stessa regione. Il risultato è riproducibile dalle impronte pubblicate. [Fotometria di riferimento](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/39a35826eeafe939b38e941bb4423c23544461d7)
