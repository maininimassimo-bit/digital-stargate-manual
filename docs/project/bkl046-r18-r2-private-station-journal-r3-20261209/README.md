# BKL-046 | Lettura del registro di prova con token ristretto

Nel collaudo v6 R2 il figlio ristretto è arrivato al lettore del registro, ma l'inizializzazione si è fermata con Win32 5 tentando di risolvere la cartella LOCALAPPDATA reale. La v6 R3 usa la propria cartella temporanea protetta durante l'importazione e la chiamata del lettore, quindi ripristina la variabile nel figlio. I controlli con processi ordinari e impersonazione reale del ruolo del lettore hanno riprodotto i casi consentito e negato. ARB e RQ hanno approvato un singolo collaudo diagnostico in stazione privata.

Nel collaudo reale R3 il figlio ristretto ha superato la verifica dell'interprete, del desktop privato, delle librerie e del codice di uscita. Il controllo finale ha segnalato una difformità nella risposta di lettura. Il codice non ha conservato quale caso né il valore effettivo, perciò l'origine della difformità resta da isolare. Alla rilettura non risultavano broker temporanei né prenotazioni R4 attive. Nessuna firma o prova con PixInsight.

Il riscontro documenta un errore della prova. La qualifica del lettore con token ristretto resta aperta.