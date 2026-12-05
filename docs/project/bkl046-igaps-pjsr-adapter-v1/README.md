# BKL-046 · Adattatore PJSR per il confronto bilineare IGAPS

L'adattatore legge e verifica i piani e il manifesto mediante File, ByteArray e CryptographicHash. Controlla l'ordine little endian, costruisce Image monocanale Float32 ed esporta la regione 62×62. I quattro documenti PJSR consultati e il binario installato su DSG‑Shared sono identificati nel file delle impronte.

Le scritture passano per il chiamante, che deve garantire il confinamento della directory della richiesta, la creazione esclusiva, la rilettura e la conservazione dell'esito in caso di errore. Il chiamante riceve il nome, i byte e l'impronta prevista. L'adattatore confronta la ricevuta di rilettura. Il contratto distingue l'inventario numerico privato dal risultato autorizzato della catena supervisionata.

Il collaudo Node emula le API PJSR secondo l'interfaccia installata. Verifica 533 aperture e chiusure, 3.192 creazioni e rilasci di immagini, 2.660 uscite e 3.990 varianze. Il rapporto numerico coincide byte per byte con il riferimento precedente. Le sei prove negative comprendono lettura corta, impronta errata, chiusura fallita, errore simultaneo di lettura e chiusura, rilettura difforme e rilascio immagine fallito. Gli errori con risorsa incerta conservano il riferimento corrispondente.

Resta da integrare lo storage del supervisore legato alla richiesta e alla prenotazione, da sottoporre a revisione il pacchetto completo e da provare l'ABI reale dopo l'ammissione. Zero esecuzioni native e zero chiusure scientifiche.
