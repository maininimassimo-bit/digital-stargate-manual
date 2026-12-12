# BKL-046 · Installatore candidato del programma MARS v13

L'installatore usa l'inventario già verificato della [candidata v13](../mars-v13-staging-console-20261203/). La modalità Inspect controlla lo schema, l'impronta, i 2.500 percorsi e l'assenza del percorso finale. L'installazione richiede PowerShell Windows con token amministrativo e rilegge ogni file prima della pubblicazione in una directory protetta nuova.

Prima di qualsiasi scrittura la modalità Install apre il lock canonico in esclusiva e verifica CURRENT.json, assenza di prenotazione e assenza di PixInsight. Sullo stato reale di DSG-Shared l'ispezione è riuscita e il tentativo di installazione si è fermato sul blocco previsto, senza creare il percorso finale. L'impronta della prenotazione v12 è rimasta identica.

Questo componente prepara soltanto il programma. La revisione del pacchetto completo include le firme e l'emissione dell'iscrizione per v13. Nessuna installazione protetta, nuova ammissione o esecuzione PixInsight è avvenuta in questo collaudo.
