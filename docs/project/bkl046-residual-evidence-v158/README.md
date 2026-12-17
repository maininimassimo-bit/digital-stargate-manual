# BKL-046 — Riferimento MDW H-alfa per la maschera di IC 1805

Il centro della griglia fissata di IC 1805 è RA 38,473°, Dec +61,092°. L'indice MDW DR1 restituisce il campo 1816 come il più vicino. Ho acquisito la versione calibrata e quella con riempimento delle sorgenti stellari. Il WCS FITS porta tutti i 15.552 punti entro l'immagine, con scala locale di 3,164″ per pixel. I due prodotti derivano dalla stessa combinazione di 12 pose. Le acquisizioni ottiche MDW sono distinte da quelle IGAPS, mentre la calibrazione fotometrica stellare MDW usa IGAPS. [MDW DR1](https://mdw.astro.columbia.edu/dr1_images.html) · [Articolo del rilascio](https://arxiv.org/html/2510.22900v1)

I valori dei due prodotti coincidono nei 9.654 punti non modificati dalla maschera FITS. Ho tenuto le celle con almeno 40 punti non interpolati e ho usato la mediana dei punti comuni. I punti in cui sono state sostituite le stelle restano disponibili solo per il confronto diagnostico.

| Maschera MDW con soli punti non interpolati | Totale | Sinistra | Destra | Alto | Basso |
| --- | ---: | ---: | ---: | ---: | ---: |
| Celle con almeno 40 punti | 178 | 24 | 21 | 28 | 32 |
| Dopo l'esclusione del quarto più luminoso | 133 | 24 | 15 | 22 | 24 |

Tutti i bordi conservano almeno 12 celle dopo l'esclusione. Il prodotto con stelle riempite, includendo anche i punti modificati, seleziona lo stesso insieme di 45 celle. Il prodotto calibrato con stelle presenti cambia due fra le appartenenze alla maschera. Sulle celle comuni a MDW e IGAPS, cinque abbinamenti hanno almeno otto celle. La sovrapposizione di Jaccard fra le selezioni più luminose varia da 0,33 a 1,00 nelle dieci viste valutabili. Le sei coppie più piccole restano senza confronto.

La maschera MDW supera il controllo di supporto che restava aperto con l'inventario IGAPS v157. La luminosità relativa della banda stretta resta un indicatore. Mancano la verifica della conservazione del segnale e la risposta nativa. Non è stata misurata una scala assoluta del flusso diffuso fra strumenti. [Risultato IGAPS v157](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/a78a1d654b110c9245b8fcec678e87230894915c)
