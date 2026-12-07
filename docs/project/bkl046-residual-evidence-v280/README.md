# BKL-046 — Rendiconto v280 e aggiornamento della conoscenza

Questa riconciliazione lega a DIFFUSE_BACKGROUND/2 e NOISE_FLUX/1 le misure di rumore sui grezzi, il confronto appaiato con DQ=0 e la separazione fra i bit di sorgente e gli altri bit. Le tre notti di controllo condividono la stessa posa brillante del 22 giugno. La rimozione dei pixel marcati come sorgenti cambia le mediane di circa 6,9–30,6 DN² a seconda di notte, CCD e direzione. La rimozione degli altri bit ha un effetto mediano inferiore a 0,07 DN² nelle celle esaminate.

I 19 casi di revisione Orion/M20 sono sintetici. Le quattro misure da tenere distinte per Orion sono fotometria a 3 e 7 pixel, PSF e fondo. Per M20, la diagnosi deve essere attribuita al processo PixInsight ammesso e alla ricevuta terminale con rilascio verificato. Restano da qualificare il servizio SCM sulla VM, il launcher esatto e le soglie native. La causa fisica del residuo ZTF resta aperta.

Il rendiconto conserva 25 assi aperti in sette famiglie e 19 criteri Owner aperti. Il trasferimento completo storico e l’accettazione finale della conoscenza restano aperti. Le otto fonti sono state rilette dai commit immutabili ai percorsi di `fonti.json`. Per riprodurre i due JSON, scaricare quelle fonti in `fonti` con i nomi indicati nell’indice ed eseguire `python -I -S -B consolida-v280.py . replica`. Due esecuzioni hanno prodotto byte identici.
