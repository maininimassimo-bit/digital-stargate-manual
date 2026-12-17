# BKL-046 · Sensibilità spaziale del contrasto Hα di N11B

Il calcolo riutilizza la traslazione congelata e i ritagli SCI/WHT delle due visite HST ACS. Esclude a turno un quadrante sia dall'apertura sia dall'anello di riferimento. I quadranti seguono gli assi pixel F550M della visita 01. L'interpolazione e il supporto comune sono identici nel confronto prima e dopo la traslazione. Il caso con tutti i quadranti riproduce il risultato precedente con tolleranza relativa di 1e-10.

| Raggio | Riduzione del divario nelle quattro esclusioni | Segno Hα dopo la traslazione |
| --- | --- | --- |
| 3″ | Migliora in 4/4 casi, da circa 56% a oltre 99% | Negativo in entrambe le visite in 4/4 casi |
| 5″ | Migliora in 3/4 casi, peggiora di circa 18% nel quarto | Concorde tra le visite in 4/4 casi, negativo escludendo x+y− |

Il risultato a 3″ resta stabile sotto le esclusioni provate. A 5″ la scelta della porzione di campo può invertire il contrasto di entrambe le visite, anche quando il loro divario quasi scompare. I casi condividono gran parte dei campioni e misurano sensibilità spaziale. Restano da verificare la PSF, le incertezze e la scala assoluta del flusso.

Gli ingressi e il riferimento sono nel [confronto di allineamento](../n11b-acs-allineamento-visite-20261203/). Lo script accetta directory di uscita, runtime Astropy/NumPy, directory SciPy e radice dell'archivio fisico.
