# BKL-046 · Stati della sessione API-probe con handle Windows reali

Verifica.py usa la macchina a stati ApiProbeSession installata e le primitive Windows NativeReadLocks e HeldNativeProcess. Controlla prima le impronte delle sorgenti. I riferimenti require e safe_path provengono dalle definizioni originali verificate, caricate senza il resto dei rispettivi moduli. Il processo Python testimone è creato e osservato tramite il suo handle effettivo. Il file di prova è aperto in lettura con condivisione che rifiuta l'accesso in scrittura.

| Caso | Esito |
| --- | --- |
| Testimone a zero | Prima dell'uscita la finalizzazione attende. Il blocco resta attivo dopo l'uscita e dopo la finalizzazione. Il rilascio formale riabilita l'accesso in scrittura e i byte coincidono con l'input. |
| Testimone a 37 | Il controllo dell'uscita respinge la finalizzazione e non invoca il rilascio. Il blocco è ancora osservabile prima della pulizia controllata della fixture. |
| Hash sorgente errato | La preparazione è respinta prima della creazione del processo e la costruzione fallita chiude l'handle del file. |

I fornitori scientifici, i riscontri UI e l'autorizzazione applicativa sono simulati. La prova non avvia PixInsight e non usa il registro canonico. Due esecuzioni su DSG-Shared hanno dato lo stesso JSON. A differenza della prova precedente, questa esercita la macchina a stati e le primitive su file reali in un test diretto, separato dal processo padre R4. [Prova del protocollo padre](../api-probe-r4-node-windows-v3-20261203/README.md)

Per ripetere, eseguire verifica.py con Python nella VM e un percorso di output nuovo. Le copie installate richieste sono individuate e verificate dal codice.
