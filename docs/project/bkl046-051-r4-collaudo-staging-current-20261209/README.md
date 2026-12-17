# R4 · Ripresa con una copia parziale di CURRENT.json

Su DSG-Shared, un processo di prova scrive `RegistryIdentity` in un ramo temporaneo di `HKCU` e sincronizza su NTFS un file di staging contenente solo metà del candidato. Il processo viene terminato a quel punto. Il `CURRENT.json` precedente è ancora intatto e il verificatore lo respinge perché il registro punta all'impronta del candidato.

La ripresa sotto blocco esclusivo conserva la copia parziale, crea un nuovo staging con nome univoco e confronta l'impronta dei byte riletti prima della sostituzione. Dopo la sostituzione verifica l'identità di lock e directory, la corrispondenza dei due artefatti e la contesa fino al rilascio del blocco. Le due esecuzioni hanno prodotto lo stesso riscontro.

Questa prova qualifica il trattamento di uno staging incompleto in replica. Per l'installatore di produzione resta da vincolare la ripresa al pacchetto firmato e al catalogo delle transizioni, in modo che un file temporaneo residuo non diventi una sorgente di pubblicazione. Il collaudo usa un arresto di processo e `HKCU`. HKLM, il gate canonico e PixInsight restano fuori dal collaudo.
