# BKL-046 — Candidato PJSR con controlli Gaia e ricevuta M20 v2

La precedente composizione PJSR v2 partiva dal ramo con le ricevute NTFS e non incorporava il controllo R4 durante le ricerche Gaia. A sua volta la revisione Gaia era basata su una variante che non emetteva la conferma terminale. L'assemblatore verifica le impronte delle quattro fonti e trasferisce soltanto il lettore Gaia controllato e il suo collegamento al chiamante. Il resto del bundle mantiene il controllo delle identità NTFS, lo schema terminale V2 e la conferma sullo stesso canale.

Il collaudo esegue il client Gaia del bundle con un processo simulato. Il percorso nominale richiede due letture del profilo e 17 ricerche prima di SPFC, e invia cinque messaggi sul canale della custodia. Il collaudo replica 12 rifiuti del chiamante e quattro rifiuti Gaia, compresa la perdita di ammissione durante il quinto cono. I rifiuti Gaia impediscono l'avvio di SPFC e l'apertura della pipe. Una seconda composizione in una cartella separata produce gli stessi byte e lo stesso riscontro.

Si tratta del componente PJSR candidato. API Gaia native, ingresso PixInsight, servizio SCM e ammissione reale restano da qualificare. Nessuna chiusura scientifica.
