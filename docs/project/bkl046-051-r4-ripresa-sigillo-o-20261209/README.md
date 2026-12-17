# Ripresa della protezione delle ricevute F06 su O:

In una replica temporanea su O: il processo chiamante salva e sincronizza un intento. L’intento lega l’identità della radice, l’operazione, la prenotazione, le identità dei tre membri e le loro impronte. Il processo di ripresa legge l’intento per SHA-256 e usa la custodia R4 per verificare la prova d’archivio. Mantiene aperti i membri e la catena delle directory durante la rilettura e l’applicazione delle DACL.

Lo scrittore viene portato a sola lettura in quattro passaggi, sui tre file e infine sulla cartella. Dopo ciascun passaggio un processo di prova si arresta. Un processo distinto riprende dallo stato verificato, completando rispettivamente 3, 2, 1 o 0 scritture. Una seconda ripresa effettua zero scritture in tutti i casi. Un intento con impronta errata e una sequenza che salta una DACL sono respinti.

L’intento e i token appartengono alla replica. La qualificazione del servizio canonico dovrà verificare i diritti sui singoli handle e legare il mandato ai byte dell’intento. Nessuna modifica dell’archivio operativo e nessuna richiesta di ammissione.
