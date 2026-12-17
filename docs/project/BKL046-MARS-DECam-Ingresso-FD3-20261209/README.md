# BKL-046 MARS DECam · ingresso FD3 e operatore R4

L'operatore verifica i file del coordinatore installato e usa il suo adattatore FD3. Il padre trasmette PID e FILETIME dal proprio handle Windows. Dopo il riconoscimento del coordinatore, legge un solo messaggio di continuità con soggetto, riscontro di ammissione e identità esatti. Il protocollo successivo riusa stdin e stdout originali.

Su DSG-Shared un testimone ha attraversato i byte effettivi dell'adattatore e il coordinatore in replica. Il testimone ha proseguito sul canale originale e il coordinatore ha rilasciato la prenotazione dopo il riscontro di uscita. L'assenza del consenso all'acquisizione ha impedito l'avvio. Un PID difforme su FD3, un soggetto difforme e l'assenza del nulla osta al rilascio hanno trattenuto le rispettive prenotazioni di replica.

Le decisioni di firma del collaudo erano simulate. L'ingresso espone il raccordo con il padre nativo. Il pacchetto completo deve ancora collegare tale ingresso alle ricevute e al firmatario operativo. Il registro canonico è rimasto senza ammissione e PixInsight chiuso.
