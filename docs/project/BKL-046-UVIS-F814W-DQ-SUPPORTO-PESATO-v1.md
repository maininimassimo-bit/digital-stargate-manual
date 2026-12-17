# BKL-046 · UVIS F814W, supporto DQ pesato dalla PSF

Il controllo riproduce byte per byte la misura pubblicata per NGC 3510 e NGC 4565. Per ogni apertura di verifica già accettata sulla griglia nativa, applica il supporto comune WCS e DQ a una PSF simulata nella posa di riferimento. Usa il nodo più vicino della libreria standard sul chip fisico e nove fasi subpixel. Si confrontano la risposta dell'apertura completa e quella dell'apertura mascherata, con il peso dell'anello aggiornato ai pixel disponibili. [Libreria PSF UVIS STScI](https://www.stsci.edu/hst/instrumentation/wfc3/data-analysis/psf)

| Raggio | Aperture che superano il criterio dell'80% | Perdita simulata sopra il 5% in almeno una fase | Casi di perdita rimasti dopo il veto sul solo centro |
| --- | ---: | ---: | ---: |
| 3 px | 1.247 | 478 | 421 |
| 5 px | 1.387 | 814 | 688 |

La risposta minima è il 31,8% di quella con supporto completo. Il veto sul solo centro esclude 183 casi. In 126 il centro risulta valido nella posa di riferimento e viene escluso dal supporto comune. La perdita simulata oltre il 5% persiste in 1.109 casi dopo il veto. Il valore del 5% è una soglia diagnostica. Il risultato confronta maschere effettive e segnale puntiforme simulato nella posa di riferimento. Le posizioni testate sono aperture di fondo selezionate con la maschera Gaia. Il conteggio non stima la frazione di stelle reali coinvolte né simula il flusso della stessa sorgente nella posa appaiata.

Per l'uso fotometrico va verificato un criterio che pesi i pixel per contributo alla sorgente, con soglia legata all'applicazione e convalida su sorgenti e visite indipendenti. NOISE_FLUX/3 resta aperto. Zero prove native e zero chiusure scientifiche.

| Artefatto | SHA-256 |
| --- | --- |
| Fascicolo su H | 5bb73f3122e4d4659e77afe2bc2a6836ddcefcb1270d0527d3f7712ab0826e9f |
| Riepilogo, riprodotto byte per byte | f3936efdbd517a301e008d32e37bfd0961e6868f2d8d6e8f901066d8c00394a2 |
| Protocollo | 8fe7ce79f4db262258b93860280b1e9ccf35f92d8590a37b4fb1d2c210c87b49 |
