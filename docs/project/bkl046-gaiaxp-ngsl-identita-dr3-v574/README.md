# BKL-046 — identità Gaia DR3 e disponibilità XP per i candidati NGSL

Per gli undici identificativi congelati in v573, si interroga VizieR per corrispondenza esatta dell’identificativo sia nel catalogo principale Gaia DR3 sia nella tabella delle rappresentazioni continue XP. I due cataloghi riportano tutti gli undici identificativi. Si confrontano poi le coordinate Gaia da CDS all’epoca J2000 con le posizioni nei FITS STIS originali, utilizzando gli identificativi Hipparcos e le impronte del dossier di selezione. [Gaia DR3 e tabella XP continua su VizieR](https://vizier.cfa.harvard.edu/viz-bin/VizieR?-source=I%2F355) · [STIS NGSL v2](https://archive.stsci.edu/prepds/stisngsl/)

Nove candidati rispettano la soglia posizionale di 2 arcsec, con separazioni comprese fra 0,094 e 1,445 arcsec. HD033793 e LHS482 rimangono in sospeso con separazioni di circa 39,25 e 5,39 arcsec. La presenza dello stesso identificativo nel catalogo XP non risolve la discrepanza posizionale. Il flag Gaia di variabilità è `NOT_AVAILABLE` per tutti, quindi la stabilità delle sorgenti va verificata a parte.

La tabella XP conferma la disponibilità dei prodotti per le nove identità posizionali confermate. La prova non include ancora i byte dei coefficienti, le matrici di correlazione o una misura del flusso. Il rapporto conserva l’URL e lo SHA-256 di ciascuna delle 22 risposte archiviate. Acquisizione e replica offline producono lo stesso JSON. Nessuna chiusura scientifica o avvio PixInsight.

SHA-256 di `riscontro.json` `ee55510c7fb93e046ec28bedb725a82f2cfa8b39545887a0f94e9e8c39122b35`.
