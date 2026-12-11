# BKL-046 · Controllo scuro delle differenze direzionali ASI2600MC

Sono state valutate 15.120 divisioni su tre serie, con sette coppie originali per serie. La geometria, la soglia e il metodo di previsione della varianza sono uguali per flat, pose non illuminate da 3 s e dark da 180 s. Il piano locale è stimato usando una metà del riquadro e viene valutato sull'altra dopo l'esclusione della striscia di separazione. Il calcolo riproduce le 2.520 righe storiche relative alle pose non illuminate.

| Serie, fase di mezzo pixel sui due assi | Solo fondo dagli altri riquadri, x / y | Anche piano locale, x / y |
| --- | ---: | ---: |
| Dark 180 s | 4,39% / 4,39% | 4,90% / 5,06% |
| Non illuminate 3 s | 4,54% / 4,57% | 5,11% / 5,18% |
| Flat 3 s | 10,59% / 10,57% | 6,20% / 12,71% |

La tabella riporta la quota di somme oltre 1,96 sigma. L'effetto direzionale osservato nei flat rimane con lo stesso stimatore di scala usato sulle pose scure. Le due serie non illuminate non mostrano una separazione comparabile fra x e y. Il confronto non distingue un effetto dell'illuminazione da altre differenze fra serie o configurazioni. Le divisioni riusano gli stessi frame e la copertura nominale resta da qualificare.

Le due esecuzioni sugli stessi ingressi hanno riprodotto il rapporto e il dettaglio compresso byte per byte. Per riprodurre passare a misura.py runtime scientifico, directory dei tre ZIP FITS, kit dei calibratori, kit del rumore a coppie escluse, rapporto del fondo locale su metà riquadro e nuovo output. I protocolli vincolano gli ingressi tramite SHA-256. Nessuna prova QHY695A o PixInsight.