# BKL-046 · Trend strumentale StarDICE r nella notte del 5 settembre 2023

Dopo il campionamento per quantili, sono stati esaminati tutti i 61 cataloghi corrispondenti alle pose in banda r sopra 30 gradi. I criteri di fotometria e la partizione pari/dispari del rango in altezza sono ereditati. In totale 26 pose superano entrambi i criteri di apertura, 10 per la stima e 16 per la verifica. [Cataloghi StarDICE di quella notte](https://supernovae.in2p3.fr/stardice/stardiceot1/data_releases/DR0/2023_09_05/) · [Campione precedente](../stardice-dr0-r-ripetibilita-20261203/README.md)

| Raggio | Pendenza strumentale (mag/massa d'aria) | Residuo assoluto mediano costante → lineare (mag) |
| --- | ---: | ---: |
| 14,3 px | 0,105 | 0,0242 → 0,0133 |
| 19,6 px | 0,157 | 0,0268 → 0,0146 |

La massa d'aria è stimata come reciproco del seno dell'altezza. Parte delle pose di verifica è sotto la massa d'aria minima delle pose di stima. Il miglioramento riguarda quella notte e quella partizione. Le pendenze dipendono dal raggio. Stima e verifica condividono la stessa notte, e non sono separati stabilità atmosferica, PSF e fotometria di apertura. Non è stato derivato un coefficiente atmosferico trasferibile né verificata la scala ACS.

Il replay usa verifica.py e fotometria.py nella stessa directory. Passare le directory summaries e inputs estratte da fonti.zip, un output nuovo e il flag --full-september. Il ricalcolo offline riproduce il JSON. L'archivio fonti su H: ha SHA-256 caacbda675784cbd269df6196cb65c5c5836770446f05e0b77c4b9a35f1af26f. Nessuna prova nativa o chiusura scientifica.
