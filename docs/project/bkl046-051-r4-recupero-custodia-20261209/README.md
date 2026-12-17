# Recupero R4 dopo l'arresto della custodia

Su DSG-Shared, un nuovo processo ha riaperto entrambi i blocchi di una replica NTFS e ricostruito la posizione del pubblicatore dalle impronte osservate. Cinque arresti con codice 73 sono avvenuti prima della risposta al pubblicatore.

| Punto di arresto | Fasi già applicate al recupero |
| --- | ---: |
| Dopo il primo file | 1 |
| Prima del selettore | 21 |
| Dopo il selettore | 22 |
| Dopo la policy nella chiave HKCU di prova | 23 |
| Dopo CURRENT.json | 24 |

Entrambi i blocchi sono rimasti in sola lettura tra i processi. Il pubblicatore ha rifiutato la copia del selettore con byte identici e identità NTFS diversa. Il test ha verificato il pacchetto completo, la contesa su entrambi i blocchi e la rimozione della chiave di prova.

Il test usa una replica locale, firme effimere e un arresto di processo. Lo spegnimento della VM, la scrittura HKLM e l'identità di servizio produttiva restano fuori da questa qualifica. Il registro di produzione è rimasto intatto e PixInsight è rimasto chiuso.
