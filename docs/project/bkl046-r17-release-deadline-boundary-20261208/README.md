# BKL-046 · Confine temporale del rilascio R4

Il collaudo usa il metodo ReleaseRecords.release del custode candidato e record isolati sul volume NTFS della VM. Inietta un orologio deterministico e usa la chiamata Windows reale nei casi in cui il flusso la raggiunge. Il rifiuto della chiamata Windows è simulato in un solo scenario.

Il riscontro documenta i cinque esiti. Quando la scadenza è già raggiunta il custode conserva active.json. Quando è raggiunta durante la scrittura della ricevuta conserva active.json anche se la ricevuta esiste. Quando il tempo scade dopo l'ultimo campionamento, la disposition Windows può ancora rimuovere active.json. È stato riprodotto anche il caso in cui la disposition fallisce e la ricevuta rimane.

Il piano proposto lega l'autorizzazione al secondo controllo, sotto blocco e con ricevuta già persistita. La chiamata successiva è irrevocabile quando Windows la accetta. La nuova clausola richiede revisione indipendente prima di essere usata per l'ammissione. Il piano precedentemente congelato e lo stato canonico conservano le impronte originali.

Riprodurre con Python isolato su DSG-Shared, eseguendo collauda-confine.py e indicando un percorso JSON di output assente. Nessuna prova nativa, ammissione o modifica a R4.