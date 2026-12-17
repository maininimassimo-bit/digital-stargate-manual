# BKL-046 | Diagnosi dell'avvio su un desktop privato

Il collaudo ripete il caso cmd.exe della diagnosi precedente sullo stesso host, con due profili e un desktop temporaneo. La lista restrittiva dei figli e verificata mentre sono sospesi. Il processo di controllo con i privilegi disabilitati deve raggiungere l'uscita 37.

| Variante | Esito |
|---|---|
| Nuova stazione finestra con nome esplicito | Win32 5 |
| Nome derivato dal logon, creazione esclusiva | Win32 183 |
| Nuovo desktop sulla stazione corrente, controllo | Uscita 37 |
| Nuovo desktop sulla stazione corrente, ruolo con lista restrittiva | 0xC0000142 |

La prova non ha esercitato il runner su una stazione non interattiva nuova. Non identifica la DLL o la risorsa responsabile e non qualifica SCM, servizio di firma o produzione. Ha utilizzato soltanto un processo testimone. Nessuna modifica alle ACL esistenti o al registro R4. Nessuna richiesta di ammissione.

Per riprodurre usare il Python del servizio in sola lettura con `-I -S -B diagnostica-desktop.py <nuovo-riscontro.json>` da un processo ordinario DSGSetup nella stessa sessione Windows. Il sorgente verifica l'impronta della diagnosi precedente prima di importarne gli helper. Confrontare i byte dei due riscontri.
