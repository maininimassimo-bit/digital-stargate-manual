# BKL‑046 · Controllo fotometrico ACS F660N in Orione sullo stesso CCD

Si usano soltanto le visite 02 e 06 del programma 13419 con due esposizioni originali F658N e due F660N per visita. Il reticolo nominale da 2″ è congelato dal confronto HLA. Il controllo conserva i centri che cadono sullo stesso CCD fisico in tutti gli otto FLC, con margine di almeno 50 pixel e spostamento medio X di almeno 2000 pixel, usando il WCS completo dei file. I criteri geometrici vengono applicati senza leggere il segnale.

Su ogni centro si campiona un disco di raggio 0,6012″ a passi di 0,1″. Si misurano il segnale al rivelatore e il segnale con sfocatura gaussiana aggiunta da 1″ FWHM. Si escludono campioni con DQ non nullo o errore non positivo e si rinormalizza la convoluzione locale sopra l'80% di peso valido. I campioni di interpolazione devono avere vicini validi. L'apertura entra con almeno l'80% di campioni in comune tra gli otto FLC. Si usa il PHOTFLAM SCI, il tempo di esposizione e l'area nominale ACS di 0,0025 arcsec² per pixel.

Si confrontano le due coppie di durate esatte per ciascuna banda e si riporta il confronto mediato, mantenendo le esclusioni e il numero di coppie con segnali positivi. Il campo è indipendente da N11B e il suo spettro è diverso. Il test confronta le ripetibilità spaziali e non attribuisce da solo gli scarti a uno spostamento della passabanda.
