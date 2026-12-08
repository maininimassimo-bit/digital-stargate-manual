# Installatore SCM di replica R3 con recupero

La variante v3 integra la verifica del buffer C# e l'ambiente Node ristretto. Prima della registrazione e del passaggio alla fase di firma registra una nuova intenzione di recupero. Il recupero acquisisce lo stesso mutex del controller, verifica le identita e le ACL delle directory radice e riconcilia tutti i servizi previsti prima di modificarli. Disabilita, ferma e rimuove soltanto i servizi temporanei accertati. Il recupero conserva i file della replica per verifica.

Nel percorso nominale, il controller acquisisce le identita dei file man mano che ne conferma la creazione o la pubblicazione. Verifica proprietari, DACL e identita delle directory. Un file estraneo impedisce il cleanup automatico. I file e le directory sono rimossi tramite handle solo dopo avere verificato le identita attese. Il verificatore della sonda e chiamato prima del cleanup e confronta le impronte delle quattro ricevute.

PlanOnly ha verificato le impronte di 17 sorgenti e la compilazione dei due helper Windows. Restano da qualificare il percorso nominale di questa versione e i tre checkpoint di interruzione reale. La replica usa risposte e chiavi di prova. Questa variante non ha ancora registrato o avviato servizi, ne ha richiesto ammissione R4.
