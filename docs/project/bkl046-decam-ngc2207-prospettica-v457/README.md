# BKL-046 — Verifica prospettica della sola banda r su NGC2207

Le notti 2024-05-03 e 2023-12-20 sono state fissate prima di accedere ai pixel. Sono le prime due notti del programma 2023A-237157 nel rango v441 dopo aver escluso quelle già misurate in v442. Sono stati acquisiti e verificati otto file FITS SCI/DQ con quattro CCD, per 85.403.520 byte. Tutti i punti zero originali richiesti erano disponibili e indicavano PS1. Il rapporto conserva l'identità delle esposizioni e le impronte di ciascun FITS. [Archivio NOIRLab](https://astroarchive.noirlab.edu/)

Si sono mantenuti la coorte di riferimento, le aperture e gli scarti di qualità già definiti. Sono risultate misurabili in entrambe le bande 303 stelle la prima notte in ordine cronologico e 299 la seconda. Il confronto con DELVE sul CCD escluso ha usato 294 e 290 stelle rispettivamente. Dai soli CCD donatori sono stati stimati gli offset nelle bande trasferite in DECam. L'esito primario richiedeva che la sola r riducesse l'RMS di r e g−r, conservando esattamente g in tutti i casi.

| Notte | Verifiche che soddisfano il criterio | RMS di g grezza (mag) | RMS di g con correzione a due bande (mag) |
| --- | ---: | ---: | ---: |
| 2023-12-20 | 4/4 | 0,019–0,024 | 0,012–0,036 |
| 2024-05-03 | 1/4 | 0,102–0,124 | 0,016–0,045 |

L'esito **5/8** è identico per la traccia centrale e le quattro variazioni. Il criterio prospettico di successo in tutte le verifiche non è soddisfatto. La scelta della sola r va valutata per notte e dipende anche dalla qualità della banda g originale. La correzione a due bande riduce l'RMS g in tutti i CCD del 3 maggio, ma in quella notte migliora insieme g, r e colore in due CCD su quattro. Le pose sono nuove e la coorte stellare è riutilizzata. DELVE usa immagini precedenti e può condividere con questi punti zero parte della calibrazione PS1. Le due repliche sono identiche ai rispettivi rapporti. [Articolo DELVE DR2](https://arxiv.org/abs/2203.16565)

