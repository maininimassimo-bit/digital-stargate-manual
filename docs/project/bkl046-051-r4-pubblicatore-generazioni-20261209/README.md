# Pubblicatore R4 con entrambe le generazioni sotto blocco

Il pubblicatore verifica il mandato, ricostruisce le fasi già applicate dalle impronte osservate e ricontrolla il mandato immediatamente prima di chiedere la scrittura. Il processo di custodia mantiene aperti entrambi i blocchi NTFS, rilegge l'intero prefisso prima di ogni sostituzione e pubblica il selettore attraverso il suo handle di staging. Il selettore conserva l'identità NTFS legata al mandato. La policy precede `CURRENT.json`.

In replica locale su DSG-Shared, il test ha percorso 24 fasi con una scrittura in una chiave HKCU isolata poi rimossa. Ha verificato la contesa su entrambi i blocchi, il rifiuto di un mandato scaduto prima della scrittura e di una fase fuori ordine, la ripresa del pubblicatore dalla decima fase mentre il processo di custodia rimaneva attivo e l'assenza di scritture dopo il completamento.

Il processo di custodia qui fornito è circoscritto alla replica e usa firme effimere. Restano da qualificare la riapertura della custodia dopo l'uscita del processo, i permessi del servizio effettivo e la scrittura della policy macchina. Il collaudo ha escluso il registro di produzione e PixInsight è rimasto chiuso.
