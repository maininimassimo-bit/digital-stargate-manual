# R4 · Custodia congiunta dell'archivio e del registro

In replica NTFS, un handle aperto soltanto per leggere gli attributi permetteva di rinominare la directory mentre l'handle era ancora aperto. Il candidato ora apre gli antenati del registro e dell'archivio con `FILE_LIST_DIRECTORY` e senza condivisione per l'eliminazione, insieme all'handle esclusivo di `host.lock`. Durante il collaudo, Windows ha respinto con codice 32 la rinomina dell'archivio, della sua directory padre e della directory di stato. Dopo il rilascio, la rinomina è riuscita e una directory sostitutiva allo stesso percorso è stata rifiutata per identità diversa.

Su DSG-Shared, le identità del registro R4 su K: e dell'archivio su O: sono state verificate insieme sotto custodia. Il risultato contiene i campi usati dal verificatore del mandato. La lettura ha trovato `CURRENT.json` con l'impronta precedente, `active.json` assente e `RegistryIdentity` assente. Gli handle sono stati rilasciati dopo la lettura.

Il candidato qualifica la custodia dei percorsi osservati. La pubblicazione richiede ancora il mandato autentico, l'adattatore elevato e la verifica delle singole destinazioni di scrittura nella stessa custodia. Nessuna modifica al coordinatore o all'archivio di produzione e nessuna richiesta di ammissione.
