# BKL‑046 · Controllo ACS F660N sullo stesso CCD in Orione

L'incrocio delle risposte HLA per Orione, M31, M82 e Kepler individua tre coppie ravvicinate del programma HST 13419 con area comune in F660N e F658N. Il legame tra immagini HLA e FLC MAST è verificato tramite i due riferimenti ai chip in ciascun header HLA. Per 12 esposizioni sono stati recuperati gli header primari e SCI originali con richieste Range verificate da Content-Range ed ETag. [HLA SIA](https://hla.stsci.edu/hla_help.html#sia)

Le visite **02 e 06** hanno 757 centri campionati ogni 2″ che restano sullo stesso CCD fisico in tutti gli otto FLC delle due bande, con margine di almeno 50 pixel e spostamento X di almeno 2.000 pixel. La stima massima è circa 3.206 pixel e offre un controllo utile rispetto allo spostamento di circa 2.921 pixel nel caso N11B. Le altre due coppie di visite non offrono campioni sullo stesso CCD con questi criteri.

La proiezione usa SIP e le intestazioni SCI, senza lookup table di distorsione. I risultati individuano una regione da verificare sui FITS integrali con WCS completa, qualità DQ e fotometria appaiata. Il controllo non misura ancora la dipendenza locale della passabanda. [Spostamento da verificare in N11B](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/1ec562fa362ecf1102987ba2f9d03f60abe13a8b)
