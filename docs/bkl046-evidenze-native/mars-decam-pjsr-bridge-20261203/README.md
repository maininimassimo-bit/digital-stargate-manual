# BKL-046 · Adattatore PJSR alla pipe DECam

L’adattatore attesta ciascuna risposta dopo la verifica della sua pubblicazione. Il frame vincola descrittore, nonce, operazione, prenotazione, sessione, richiesta, invocazione e SHA-256 della risposta. Le due fasi valide condividono una sola apertura della pipe. Il consenso Orion già previsto dal produttore v347 resta richiesto per M20.

Due repliche Node hanno verificato cinque casi con API PJSR simulate. Pubblicazione incerta, consenso mancante, nonce del consenso alterato ed errore di flush hanno impedito l’elaborazione M20. I due frame positivi coincidono byte per byte con la serializzazione del verificatore Python v348.

L’adattatore è una candidata separata. Il comportamento di File sulla build installata e la composizione col padre nativo restano da collaudare dopo revisione e ammissione R4. Nessuna elaborazione scientifica.
