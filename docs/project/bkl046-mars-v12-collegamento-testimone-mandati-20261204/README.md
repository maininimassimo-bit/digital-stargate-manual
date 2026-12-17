# BKL-046 MARS v12 · Legame fra tentativo di chiusura e ricevuta di uscita

Il componente candidato prepara i byte canonici del tentativo soltanto dopo la verifica del mandato CLOSE e dell’identità osservata della finestra. Mantiene un contesto monouso. Per completarlo richiede i byte esatti del tentativo conservato e la ricevuta della primitiva con PID, creazione, finestra, un solo comando di chiusura, uscita zero e stesso handle. Il risultato include l’impronta dell’esatto tentativo nel formato atteso dal mandato RECONCILE.

Il verificatore preesistente, riletto a SHA-256 e usato senza modifiche, accetta l’uscita generata in presenza del mandato RECONCILE di laboratorio. Sono respinti 16 controlli, fra cui mandato scaduto, finestra diversa, fiducia incompatibile, firma assente, contesto contraffatto, tentativo già presente o alterato, seconda conclusione, uscita difforme e riuso del mandato CLOSE per riconciliare. Due esecuzioni hanno prodotto lo stesso rapporto.

Il collaudo usa chiavi effimere e una ricevuta della primitiva costruita in memoria. Per l’integrazione reale l’esecutore deve verificare la provenienza del trust, aprire gli oggetti protetti, pubblicare il tentativo in modo esclusivo e trattenere lo stesso handle di processo. Il componente qui collaudato trasforma e lega le evidenze. L’esecutore completo e i mandati di produzione restano da qualificare e revisionare. Nessuna azione è stata inviata a PixInsight e nessuna modifica è stata fatta al registro R4.

[Riscontro](riscontro.json) · [Componente](collega.cjs) · [Collaudo](collauda.cjs)