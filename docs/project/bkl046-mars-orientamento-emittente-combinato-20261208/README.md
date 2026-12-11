# Emittente SCM per la replica grafica R3

L'adattatore riusa l'emittente e il verificatore dei permessi R3. Accetta solo il servizio temporaneo derivato dal nonce del lotto, in Sessione 0 con il token ristretto e il SID atteso. Verifica di nuovo il token quando il vault viene chiamato e usa soltanto il blob DPAPI di prova del ruolo operatore. Il registro e la directory dei claim devono essere i percorsi esatti della replica su O:. I due endpoint sono derivati da nonce e ruolo. Il modulo non installa servizi.

Nove controlli del perimetro hanno verificato la configurazione nominale, la separazione dei due endpoint e i rifiuti dell'account di produzione, del registro canonico, della directory di claim estranea, di un SID divergente, dell'endpoint errato, di chiavi di configurazione non previste e del token interattivo.

Restano l'avvio tramite il controller SCM isolato, i due peer con PID e ora di creazione verificati e la prova dei tre permessi con il testimone grafico. Il presente collaudo non ha usato il registro R4 canonico o avviato PixInsight.
