# BKL-046 — pesatura frazionaria dei bordi nelle ali CFA

Il replay rilegge le pose dei due campi e riproduce le misure precedenti basate sul centro del pixel. Per ogni pixel stima la frazione di area dentro l’apertura circolare proiettando griglie 8 × 8 e 16 × 16 sulla sfera. La fascia d’ala è da 12″ a 16″, il denominatore usa il flusso entro 16″ e il fondo mediano usa l’anello da 24″ a 28″. Si confrontano solo misure presenti in tutte le varianti.

| Campo | Righe appaiate | Mediana della variazione dal centro a 16 × 16, intervallo fra parità (punti percentuali) | Massimo P90 fra parità, centro a 16 × 16 | Massimo P90 fra parità, 8 × 8 a 16 × 16 |
| --- | ---: | ---: | ---: | ---: |
| IC 1805 | 168 | +0,49 a +0,58 | 2,182 | 0,092 |
| M8–M20 | 158 | −0,01 a +0,04 | 0,381 | 0,028 |

Fissare il fondo alla stima con centro del pixel conserva quasi per intero lo spostamento mediano su IC 1805. In entrambi i campi la differenza tra le due griglie frazionarie è inferiore alla variazione introdotta passando dai centri alla pesatura frazionaria. Il confronto verifica la sensibilità al bordo nelle aperture osservate. Le griglie assumono segnale uniforme all’interno di ciascun pixel e non ricostruiscono una PSF subpixel. Restano necessari un fondo indipendente e il confronto nativo.

Per riprodurre usare verifica.py con il nome del campo e gli argomenti del replay originale. L’archiviatore verifica le misure con centro del pixel rispetto al precedente rapporto, poi comprime le tabelle complete. [Misura a scala angolare comune](../cfa-ali-scala-angolare-20261203/README.md)
