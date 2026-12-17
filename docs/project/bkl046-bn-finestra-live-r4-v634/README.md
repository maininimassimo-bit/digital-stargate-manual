# BKL-046 — Testimone grafico dal vivo sotto prenotazione R4

Il custode esegue il codice R4 installato con un registro isolato. Il padre avvia e mantiene l'handle originale di un testimone WinForms. Computer Use acquisisce la schermata e il valore del terminale della finestra associata al PID del testimone. Il terminale riporta operazione, prenotazione e impronte dello script e del record finale. Computer Use invia un singolo clic sul comando Chiudi e verifica che la finestra scompaia. Il padre osserva l'uscita zero sullo stesso handle, 521,4 ms dopo il clic e prima del timer del testimone.

Lo stesso rapporto di custodia riunisce i reperti della finestra e i 24 XISF verificati. Il banco ha inviato un solo rilascio, confermato dalla ricevuta riletta nel registro isolato. L'impronta di active.json di produzione coincide prima e dopo.

Il testimone è WinForms e i file PJSR/XISF provengono da sostituti di test. PixInsight è rimasto chiuso. L'acquisizione e il clic sono stati pilotati da Computer Use nella sessione interattiva, mentre il banco attendeva gli artefatti. La prova non qualifica ancora l'avvio o la chiusura di PixInsight, né l'integrazione automatica dell'osservatore nel launcher di produzione.

[Riscontro](riscontro.json) · [Banco R4](collauda.cjs) · [Padre](padre.py) · [Verificatore finestra](verifica-finestra.py)
