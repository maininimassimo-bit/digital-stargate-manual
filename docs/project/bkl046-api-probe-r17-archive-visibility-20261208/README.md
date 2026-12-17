# BKL-046 · Pubblicazione dell'archivio post-uscita interrotta

Il piano API-probe distingue la ricevuta del processo nativo nella directory dell'operazione dall'archivio permanente del padre. Il provider candidato corrente crea il percorso finale prima di scrivere separatamente ZIP e rendiconto. La proposta prepara entrambi in una directory intermedia, li rilegge e rinomina la directory verso il nome finale tramite il suo handle NTFS originale. La rinomina non consente sovrascrittura. In caso di errore la preparazione rimane disponibile per diagnosi senza un secondo tentativo automatico.

| Scenario | Risultato osservato |
| --- | --- |
| Ordinario | Nome finale presente con entrambi i file verificabili |
| Processo terminato dopo la verifica del solo ZIP | Solo preparazione intermedia, nome finale assente |
| Processo terminato dopo la verifica di entrambi i file ma prima della rinomina | Preparazione completa, nome finale assente |
| Processo terminato dopo la rinomina ma prima della conferma | Nome finale presente e completo, conferma assente |
| Destinazione preesistente | Contenuto preesistente intatto, preparazione conservata |

Il test controlla la relazione fra impronta, lunghezza dello ZIP e rendiconto. Le interruzioni avvengono in processi Windows distinti su NTFS nella VM. Il banco usa documenti sintetici, una guardia di prova e controlli locali di lettura. Non esercita perdita di alimentazione, scrittori concorrenti con permessi equivalenti, il provider installato o un flusso nativo. Una pubblicazione completa dopo la rinomina non implica che il processo padre abbia concluso normalmente, che il custode abbia rilasciato la prenotazione o che l'esito sia scientificamente accettato. Il problema R17-01 relativo agli effetti nella directory di lavoro resta distinto e aperto.

Ripetere da archivio estratto con Python su DSG-Shared, verso un riscontro assente:

    python -I -S -B collauda.py replica.json O:\dsg-shared-runtime-v3
