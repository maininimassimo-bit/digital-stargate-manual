# BKL-046 · Copertura utile del campione StarDICE in banda r

Il campione contiene 16 pose per notte in tre date. Le pose sono selezionate uniformemente per quantile di altezza sui metadati sopra 30 gradi, prima del controllo dei cataloghi. Tutti i 48 cataloghi sono disponibili. Si riusano il criterio astrometrico e i due raggi di apertura da 14,3 e 19,6 px del controllo precedente. [Archivio StarDICE DR0](https://supernovae.in2p3.fr/stardice/stardiceot1/data_releases/DR0/) · [Controllo precedente](../stardice-dr0-fotometria-20261203/README.md)

| Notte | Cataloghi conformi | Contributo segnalato nelle aperture |
| --- | ---: | ---: |
| 2023-02-14 | 0/16 | 16/16 |
| 2023-09-05 | 6/16 | 7/16 |
| 2023-11-07 | 0/16 | 15/16 |

Il modello esplorativo avrebbe stimato una pendenza con almeno quattro punti di addestramento e ne avrebbe valutato il residuo su almeno tre pose distinte, con partizione pari/dispari del rango fissata prima della misura. Nella notte del 5 settembre le sei pose valide si dividono in quattro e due. Non viene stimato alcun coefficiente. Una verifica separata può misurare quanto il risultato dipenda dal raggio e valutare una correzione di apertura su sorgenti di controllo.

Per riprodurre, estrarre fonti.zip, tenere verifica.py e fotometria.py nella stessa directory ed eseguire verifica.py con le directory summaries e inputs e un output nuovo. Il ricalcolo offline ha restituito lo stesso rapporto. Archivio fonti su H: con SHA-256 5915a67dc8d7f67198603d954c0c1bfb70247a49920af72794bbfc5dd97c8d93. Nessuna calibrazione assoluta o prova nativa.
