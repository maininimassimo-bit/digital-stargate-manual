# Custodia del permesso API-probe R4

Il riesame tecnico ARB del soggetto 09795a393cb99985d525ebf6cc2d1fad3b3c372ab441d9366deb9c9e6c38770f ha bloccato l'integrazione. Il banco originale accettava uno snapshot con il permesso assente o sostituito. ARB ha anche riprodotto il mascheramento della perdita del custode quando falliva la chiusura dell'handle di staging.

La candidata usa l'identità NTFS della directory di PREPARE e quella del file alla pubblicazione. Conserva dimensione e SHA-256 nel registro delle evidenze, richiede il permesso prima della chiusura e verifica il membro nello ZIP post-uscita. Il provider verifica l'impronta dello ZIP prima della copia permanente. Un errore di staging mantiene la causa primaria e aggiunge gli errori Win32 di cleanup alle note dell'eccezione. Se la chiusura fallisce dopo la rinomina, il file già pubblicato viene conservato per la diagnosi.

Il rapporto di replica copre nove casi su NTFS nella VM DSG-Shared, inclusi lo stesso contenuto con identità sostitutiva, la rimozione dopo la ritenzione, una collisione e la sostituzione della directory. Il banco usa i corpi AST esatti del publisher e dello store candidato, le primitive Win32 effettive e lo snapshot H002, con custode e uscita simulati. I file e il registro di produzione restano fuori dal banco.

Resta aperta R17-01. L'esclusiva della prenotazione protegge dall'ammissione concorrente in replica. La perdita del custode successiva alla pubblicazione lascia il permesso utilizzabile dall'istanza originale; la candidata conserva quel comportamento per permetterne il riesame esplicito. Questa qualifica non copre il launcher integrato, RQ, il PJSR nativo né l'ammissione R4.

## Riproduzione

Dalla radice del pacchetto estratto, con CPython 3.12 su DSG-Shared, eseguire:

    python -I -S -B collauda-candidata.py O:\dsg-shared-runtime-v3 baseline riesame riscontro-ripetizione.json

Il banco crea e rimuove solo la propria directory temporanea. Il nome del riscontro deve essere nuovo.
