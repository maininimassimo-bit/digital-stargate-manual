# BKL-046 | Verifica dei SID di sistema nel token ristretto

La replica mantiene lo stesso ruolo sintetico, le stesse ACL temporanee e il runtime privato verificato. Il controllo con soli privilegi disabilitati raggiunge l'uscita attesa 37 sia con cmd.exe sia con Python. I cinque profili con lista restrittiva, quello di riferimento e quattro combinazioni di SID documentati, restituiscono 0xC0000142 per entrambe le immagini.

Sono provati Restricted Code, Authenticated Users, entrambi e, nell'ultimo profilo, anche Interactive e il SID di logon della sessione corrente. Il banco verifica l'elenco nel processo sospeso prima di riprenderlo. Nessun profilo aggiunge il SID proprietario o un SID amministrativo. Nei token con lista i controlli del perimetro di prova restano identici e non si creano nuovi oggetti. I diritti dei file e l'esito di avvio valgono per la replica osservata. L'esperimento non identifica la DLL o la risorsa responsabile e non qualifica il servizio.

Per riprodurre, usare il Python firmatario con -I -S -B passando diagnostica.py e un nuovo percorso JSON assente. I sorgenti precedenti sono verificati per SHA-256 prima della strumentazione. Nessuna modifica alle ACL esistenti, al coordinatore o all'installazione di PixInsight. [SID Windows noti](https://learn.microsoft.com/en-us/windows/win32/secauthz/well-known-sids)
