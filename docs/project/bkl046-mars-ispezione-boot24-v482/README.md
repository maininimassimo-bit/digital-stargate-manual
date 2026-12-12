# BKL-046 — Ispettore MARS dopo il riavvio

L'esecutore v482 ha una sola funzione operativa. Apre in lettura la directory amministrativa, l'intento v466, il file di blocco amministrativo e i componenti del manifesto. Verifica le identità NTFS dell'intento e della destinazione e le impronte del manifesto e dei 14 file. Rileva l'eventuale presenza di marcatore, ricevuta o risultato protetti. Un errore di accesso non viene classificato come assenza.

Con i marcatori assenti, rilegge gli 800 file con il verificatore originale tramite il manifesto custodito, poi ricontrolla boot, SCM e R4. L'unico codice SCM riusato interroga stato, configurazione, trigger, azioni di errore e ACL. Il risultato mantiene distinta l'assenza del marcatore attuale dall'impossibilità di attestare un avvio nel boot precedente tramite il solo SCM. Non emette un'ammissione o un'autorizzazione alla ripresa.

Il collaudo con token ordinario verifica il rifiuto dell'ingresso elevato, il trattamento dell'accesso negato a un marcatore e il passaggio al controllo Before. Nessun servizio, PixInsight o scrittura R4 durante il collaudo. Il riscontro reale elevato richiede l'esecuzione di Inspect sul boot corrente.
