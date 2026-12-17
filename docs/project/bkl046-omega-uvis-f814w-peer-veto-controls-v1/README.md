# BKL-046 — Controlli per la riammissione dei pixel su Omega Centauri

Il replay conserva tutti i 1.024 candidati a eventi transitori scelti in precedenza senza consultare le maschere. I candidati provengono dalle stesse due pose lunghe GO-15594 usate nella diagnosi fotometrica, con una selezione distinta da quella dei tre casi stellari. Le coordinate dei candidati restano congelate. Le posizioni nella posa gemella sono ricalcolate con la WCS FPR effettivamente usata per la regola di riammissione.

| Insieme | Candidati eleggibili | Riammissioni con il campione più vicino | Riammissioni con tutti e quattro |
| --- | ---: | ---: | ---: |
| Esclusi da DQ256 con DQ centrale d'archivio 0 o 64 | 764 | 737 | 662 |
| Sottoinsieme con eccesso nella gemella ancora inferiore a un quarto dopo la proiezione FPR | 754 | 731 | 658 |

Il controllo riproduce anche la contingenza precedente delle due maschere ricalcolate. Entrambe escludono 764 candidati, entrambe ne conservano 259 e una sola esclusione scompare con DQ256. Tutti i 764 candidati eleggibili hanno una sola estensione della gemella con il margine richiesto.

Le due regole basate sulla pulizia della gemella lasciano passare molti dei candidati posti sotto controllo. Il risultato esclude la conservazione di tutti i veti in questo campione. Gli eventi restano candidati senza classificazione indipendente certa. Il secondo conteggio ricontrolla solo il rapporto tra gli eccessi, non applica nuovamente l'intera selezione. Il campione non fornisce un tasso di falsi recuperi, non qualifica il recupero fotometrico e non chiude criteri scientifici.
