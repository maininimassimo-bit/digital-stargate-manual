# BKL-046 MARS DECam v4 — chiusura firmata del testimone grafico

Il servizio SCM temporaneo e ristretto di DSG-Shared, in Sessione 0,
ha verificato la prova firmata di una finestra Qt nella sessione 2.
Il firmatario v4 ha effettuato 16 letture effettive della stessa prenotazione
R4 in replica e ha usato una chiave Ed25519 effimera protetta con DPAPI
CurrentUser per emettere il mandato CLOSE_NATURAL. La preparazione
scientifica e le approvazioni del fascicolo erano simulate.

Il testimone ha verificato la firma e il vincolo alla prova, alla richiesta
e alla prenotazione. Il collaudo ha osservato il rifiuto di firma alterata,
richiesta diversa, scadenza e riuso. Dopo il solo mandato valido l'osservatore
ha inviato WM_CLOSE alla finestra identificata tramite HWND, PID, sessione
e FILETIME. Ha osservato la scomparsa della finestra e l'uscita del padre
con il codice atteso della fixture. La rilettura indipendente del PNG
coincide con il rapporto.

Il custode in replica si e' fermato all'EOF previsto senza ricevere RELEASE.
La prenotazione di replica resta presente. Il CURRENT.json canonico aveva
l'impronta attesa e il registro canonico era libero. Il servizio temporaneo
risultava rimosso e PixInsight chiuso. L'esito riguarda la chiusura tecnica
del testimone e non attesta un'ammissione o un risultato scientifico.

Qualifica.ps1 fissa le dipendenze condivise e le relative impronte.
Il PNG e il materiale delle chiavi effimere non sono pubblicati.
