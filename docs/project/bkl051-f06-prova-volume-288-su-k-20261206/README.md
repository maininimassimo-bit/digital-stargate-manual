# BKL-051 F06 · Prova di capacità e trasferimento per 288 file

Su DSG-Shared, Node 24.22.3 con l’impronta prevista dal candidato ha creato 288 file sintetici distinti usando il roster proposto delle due sessioni da 144. Ciascun file occupa la dimensione storica di 11.895.808 byte. O: ha contenuto tutti i 3.425.992.704 byte durante la copia verso il volume fisico K: attraverso la condivisione dedicata. Le due copie sono state presenti contemporaneamente.

| Passaggio | Tempo osservato |
| --- | ---: |
| Generazione, sincronizzazione e chiusura su O: | 35,7 s |
| Lettura verificata di O:, copia e sincronizzazione su K: | 68,8 s |
| Riapertura e verifica delle destinazioni | 29,9 s |

I 288 digest SHA-256 riletti su K: coincidono con quelli dei file sorgente. Tutti i 288 tentativi di riapertura in creazione esclusiva hanno restituito EEXIST. Il verificatore del rapporto ha ricalcolato tutti i digest con un’altra dimensione di blocco. Le due directory di prova sono state rimosse e le radici hanno conservato la loro identità. Il margine minimo osservato su O: durante la prova è stato 2.362.265.600 byte, pari a circa 2,20 GiB.

Il risultato riguarda byte sintetici, con la lunghezza dei file storici, trasferiti da un processo Node isolato. Restano da verificare i file generati dalla camera, la dimensione dei registri e dei temporanei, l’uso della destinazione da parte del processo di acquisizione e l’ammissione R4. I tempi registrati valgono per la prova eseguita.

SHA-256 del rapporto: `985d1234fae546cd296506f8ae7782b0cf475ea4f88163ff690c8fb3348164a9`.
