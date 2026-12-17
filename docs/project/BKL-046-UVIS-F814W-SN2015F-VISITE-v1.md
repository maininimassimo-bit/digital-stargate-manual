# BKL-046 · UVIS F814W, verifica tra due visite di SN 2015F

Quattro esposizioni a puntamento fisso del programma HST 14611 sono state acquisite come FLC completi da MAST. Le pose id6901p8q e id6901paq durano 422 s, mentre id6902ktq e id6902kvq durano 425 s. Tra le coppie intercorrono 46,823 giorni. I prefissi coincidono con le catture archiviate, i piani SCI, ERR e DQ hanno dimensioni coerenti e la rilettura su H conferma le quattro impronte SHA-256. I FITS non includono checksum HDU.

Il confronto usa blocchi di verifica definiti prima di leggere i residui. La WCS della prima visita fissa la griglia. Nella seconda visita si usa il centro nativo più vicino, a una distanza massima misurata di 0,649 pixel. Si preservano maschere DQ, supporto delle aperture e covarianza di ricampionamento. La maschera usa 107 sorgenti Gaia DR3 con posizione all'epoca di riferimento, senza correzione di moto proprio. I due modelli SN e i due modelli di ammasso provengono dai campi precedenti. Nessuna posa di SN 2015F entra nella stima dei coefficienti.

| Raggio | Aperture comparabili su apertura di verifica iniziale | Visita 1, modello SN 2009ib | Visita 2, modello SN 2009ib |
| --- | ---: | ---: | ---: |
| 3 px | 88/259 | 85/88 | 83/88 |
| 5 px | 96/306 | 89/96 | 87/96 |
| 9 px | 110/310 | 102/110 | 106/110 |

La copertura riportata usa il modello condizionato al gradiente calibrato su SN 2009ib. Il raggio di 5 px resta sotto il 95% nominale in entrambe le visite. Dei 294 confronti fanno parte raggi diversi sulla stessa scena e alcune regioni hanno una sola apertura. I minimi per blocco descrivono il campione e non stimano una garanzia probabilistica locale. Questo è un singolo campo esterno con due visite e nessuna immagine condivisa. La riproduzione ha generato lo stesso rapporto byte per byte. NOISE_FLUX/3 resta aperto. Zero prove native e zero chiusure scientifiche.

| Artefatto | SHA-256 |
| --- | --- |
| Fascicolo su H | ca133dad22df8c9295b29a10d9dff09715d5d5746f1a79fc0f2f3df831d235a2 |
| Rapporto | 8b8691f59f5b04892993ebf1f9c7aa797b3d9db3391052d6b8ae90d4be5f1b89 |
| Protocollo | 68a7e9eacb7217e6b06d580a5022e65f90188de42ee87bb34abdacce256d0a9b |
