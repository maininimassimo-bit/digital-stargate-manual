# BKL-046 MARS PJSR v382

Il candidato esegue il precheck prima di chiedere il permesso ACQUIRE e lo ripete dopo la firma, prima di consumare il nonce. Il controllo condiviso verifica la forma del profilo, tre selettori distinti, l'adattatore UIA e le impronte di PixInsight, Qt e R4. Il padre lo ripete anche nel proprio contesto.

Nel test offline il profilo assente, i selettori duplicati e la DLL simulata alterata sono stati respinti. Quattro osservazioni simulate da 1,7 secondi hanno attraversato la chiusura in circa 6,9 secondi. Il limite d'azione è al massimo 18 secondi, richiede almeno 14 secondi di validità residua del permesso e mantiene un margine prima della scadenza. La prova respinge permessi scaduti o troppo brevi. START dispone di margine rispetto al timeout del firmatario.

Il profilo reale è assente. I controlli di custodia del nonce, ambiente di esecuzione e collaudo integrato segnalati da ARB restano aperti. Il pacchetto contiene la correzione offline e le prove, senza sostituire il manifest storico. Nessuna ammissione o esecuzione scientifica.