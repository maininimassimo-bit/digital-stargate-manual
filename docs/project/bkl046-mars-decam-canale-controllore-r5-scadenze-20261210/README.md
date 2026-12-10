# Scadenze del canale amministrativo DECam R5

ARB ha riprodotto il rifiuto della candidata precedente dopo 15 secondi di attesa e 36 di elaborazione. Il canale applicava lo stesso termine di 50 secondi alla ricezione e alla risposta.

Il nuovo canale distingue attesa della richiesta, risposta e conferma, con limiti di 95, 60 e 5 secondi entro 210 secondi complessivi dopo il collegamento. Il controllore può verificare durante l'operazione che il client sia ancora connesso, che le identità coincidano e che la finestra di risposta sia valida.

Su DSG‑Shared, la replica ha usato una pipe Win32 e processi separati. Con scadenze ridotte ha completato uno scambio in cui attesa ed elaborazione superavano insieme il limite della sola risposta. Ha anche respinto un client che chiudeva la pipe prima della chiamata protetta. Le operazioni SCM erano simulate. L'integrazione con l'annullamento del launcher e con i punti di ingresso SCM resta da completare.
