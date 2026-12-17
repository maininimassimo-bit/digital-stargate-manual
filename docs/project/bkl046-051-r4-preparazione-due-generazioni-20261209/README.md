# Preparazione R4 delle due generazioni con ripresa

Il collaudo usa una replica NTFS locale e applica una DACL protetta alla creazione di `state-v2`, del relativo `host.lock` e del selettore di staging. Il lock nuovo diventa di sola lettura. Il processo di prova rilegge le ACL e registra le identità dei file, le catene delle directory e lo SHA-256 del selettore. Il processo chiamante salva e sincronizza il riscontro prima di autorizzare il passo successivo.

Il secondo processo rilegge il riscontro per impronta. Sotto entrambi i lock, confronta le identità, le ACL, il selettore e l’assenza di prenotazioni. Solo allora imposta la sola lettura sul lock storico. Una nuova osservazione usa il verificatore a due blocchi e controlla la stessa identità del selettore.

Un arresto dopo la protezione del lock storico consente la ripresa con il riscontro già salvato. Un arresto dopo la creazione della directory, prima di avere un riscontro identificabile, blocca una seconda preparazione e lascia il lock storico scrivibile. Il collaudo respinge anche un’impronta errata e una prenotazione presente.

L’eseguibile di prova è confinato a repliche temporanee su C:. Le DACL sono assegnate a identità di prova. Restano da qualificare i ruoli effettivi sul namespace canonico e il mandato di pubblicazione.
