# Revisione indipendente ARB del pacchetto v417

La revisione ha ricalcolato le impronte di ZIP e manifest e verificato tutti gli 802 file senza estrazione. Esito favorevole per il solo materiale offline. Esito sfavorevole alla prova privilegiata.

1. Serve una ricevuta durevole distinta dopo i controlli finali. Un arresto dopo la pubblicazione può lasciare un bundle DPAPI valido prima della verifica ACL e R4. La promozione deve richiedere ricevuta, impronta, tentativo ed esito SCM concordi. Collaudare interruzione, timeout e perdita della risposta.
2. La sonda e il bootstrap usano lo stesso nome e percorso. L'installatore v375 richiede percorso e servizio assenti e prepara un output diverso. La transizione deve partire dalla sonda spenta e verificata e chiudersi in uno stato sicuro in caso di errore.
3. Il collaudo privilegiato deve controllare anche acquisizione, originale, assenza del rilascio e diritti effettivi sui due record originali.
4. Il bundle di lavoro con proprietario SID del servizio e diritto Modify non è una sorgente amministrativa sigillata. Prima del passaggio a V2 occorre proteggere il risultato e verificare i diritti effettivi di modifica, eliminazione, WRITE_DAC e WRITE_OWNER sotto il token reale.

Il verbale è un riscontro della revisione delegata. Non contiene firme crittografiche, approvazione RQ o autorizzazione di installazione.
