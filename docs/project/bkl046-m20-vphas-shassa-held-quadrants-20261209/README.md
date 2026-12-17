# BKL-046 — morfologia Hα nel campo centrato sulla Trifida

Il protocollo è stato fissato prima del calcolo (SHA-256 afe01b76162cca86c1c61ff5a29e19b0f8d543172ee1ace8ed5add94a8ffd3fd). Ogni cella è un pixel nativo della mappa SHASSA 153 con continuo sottratto. La mediana VPHAS+ usa posizioni comuni a NB_659 e r, almeno 20 campioni e il 75% del supporto per cella, almeno tre campioni in ciascun sottoquadrante e una sola coppia ordinata di CCD. Si stimano separatamente per coppia di CCD i modelli piano, piano+r e piano+r+SHASSA, escludendo un quadrante celeste dalla stima. [Coppia VPHAS+ verificata](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/a41b7d425e2542930b1d2a2b5828d55ca0966693) · [Riferimento SHASSA](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/eae3c0a886bcd58db131d99c81a0e8e07b89e083)

| Confidenza minima | Celle | Controlli valutabili | Errore ridotto aggiungendo SHASSA | Coefficiente SHASSA positivo |
| --- | ---: | ---: | ---: | ---: |
| 1 | 303 | 9 | 8 | 9 |
| 90 | 218 | 6 | 5 | 6 |
| 100 | 58 | 0 | 0 | 0 |

A soglia 90, per il CCD 83 l'errore quadratico medio in radice diminuisce in tutti e quattro i quadranti esclusi. Nel quadrante 0 del CCD 82, con sei celle di verifica, sale da 29,50 a 35,52 ADU. Il rapporto conserva anche i casi senza supporto sufficiente. Le due repliche sono identiche byte per byte.

Il risultato indica concordanza morfologica relativa in gran parte del supporto valutabile. Le celle sono comparate a scala comune di campionamento, con risposte effettive e PSF ancora da misurare. La banda r può contenere emissione di riga e il coefficiente SHASSA non è una calibrazione assoluta. Zero avvii PixInsight e zero chiusure scientifiche.