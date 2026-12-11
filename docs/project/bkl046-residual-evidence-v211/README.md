# BKL-046 · Sessione nativa del supervisore Drizzle

Il modulo collega il processo originale restituito dal launcher alla prenotazione R4, allo scambio PJSR, alla consegna all'helper e al controllo terminale. Il supervisore passa alla finestra solo quando il marcatore di console è stato emesso e sincronizzato, e il record di prontezza lega i byte della ricevuta alla prenotazione. La verifica della console avviene sullo stesso handle prima della chiusura.

Due prove con API PJSR simulate hanno verificato l'ordine pubblicazione, console, flush, prontezza. Il lato Python ha verificato che la sola presenza della ricevuta non interrompa lo scambio. Prontezza estranea, processo già uscito e scadenza sono stati respinti.

Il nuovo collegamento completo deve essere collaudato con il padre attestato e il provider interattivo operativo. Nessun avvio PixInsight o richiesta di ammissione.
