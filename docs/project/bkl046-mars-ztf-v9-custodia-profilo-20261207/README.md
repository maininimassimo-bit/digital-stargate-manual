# BKL-046 MARS ZTF v9 — custodia del profilo da parte del processo padre

La richiesta del controllo PJSR viaggia sul canale R4 già attribuito al processo originale. Il padre ricostruisce l'intero frame da slot, prenotazione, directory, PID originale e nomi dei file attesi. Verifica gli handle del processo e la registrazione R4 prima della risposta. Una variazione chiude il canale. Il profilo viene rilevato prima dell'avvio per escludere file preesistenti dello slot. Durante il tentativo vengono verificati gli identificativi della catena di directory, l'integrità dei tre file dello slot ordinario e il tipo dei file apparsi nello slot dedicato.

Il collaudo ha usato una named pipe reale, processi Node distinti, handle di processo reali e una replica NTFS del registro. Verificati un caso valido e nove rifiuti, tra cui PID estraneo, slot diverso, hard link sul profilo, modifica allo slot primario e rilascio del coordinatore. Tutti i casi hanno anche verificato il rifiuto della collisione prima del lancio.

Restano l'integrazione nel launcher scientifico completo e la verifica nativa delle scritture effettuate da FilterManager. L'attuale verifica del profilo osserva gli identificativi dei percorsi e l'integrità dei file ai punti di controllo. La prova non attesta l'esclusione di scritture transitorie tra due osservazioni. Nessun avvio PixInsight e nessuna richiesta di ammissione.
