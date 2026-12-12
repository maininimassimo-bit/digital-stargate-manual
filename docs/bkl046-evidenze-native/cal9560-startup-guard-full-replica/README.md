# BKL-046 — Ticket e finestra dello stesso testimone CAL-9560

Il WinForms originale ha avviato un ponte Node figlio. Il ponte ha atteso senza ticket. Il custode R4 in un registro temporaneo ha associato il processo WinForms e l’emittente ha verificato la sua vitalità Windows prima di pubblicare il ticket firmato. Il ponte ha consumato il ticket controllando il PID del padre. Il testimone ha depositato il risultato già calcolato e lo ha mostrato in console. Il supervisore ha accettato il claim, acquisito la finestra, verificato l’uscita zero e riletto la ricevuta R4 per la stessa prenotazione.

Il caso senza record originale ha lasciato il ticket assente. Il ponte è scaduto, il supervisore non ha richiesto la chiusura e la prenotazione di prova è rimasta trattenuta. Il banco ha poi chiuso il proprio testimone.

Riproduzione su DSG-Shared. Preparare lo staging del supervisore di avvio, aggiungere i moduli del banco ticket-live-replica e i moduli ticket del renderer con l’emittente candidato. Usare testimone.ps1 e replay.py di questa cartella. Concatenare exit_receipt.cjs da saturation-release-readback-replica e consumer-tail.cjs. Passare a replay.py gli input, una nuova uscita vuota, lo ZIP v785, coordinator.py installato, node.exe e lo script concatenato.

La prova riutilizza le metriche v785 e usa WinForms al posto del runtime PixInsight. Il firmatario è effimero e il registro canonico è rimasto intatto.
