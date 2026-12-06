# Carico dei pixel table per la riduzione MUSE A826

La lettura controlla solo le intestazioni FITS dei 24 IFU di ciascuna delle quattro pose. I sette vettori a 32 bit corrispondono alle colonne definite dal sorgente MUSE 2.8.7. Le intestazioni dichiarano limiti spettrali entro l'intervallo predefinito da 4000 a 10000 Å. I conteggi non sono misure di memoria residente né una verifica dei singoli campioni di lunghezza d'onda.

| Posa | Righe sommate | Payload delle sette colonne |
| --- | ---: | ---: |
| 01 | 334.142.893 | 9.356.001.004 byte |
| 02 | 334.142.922 | 9.356.001.816 byte |
| 03 | 334.142.780 | 9.355.997.840 byte |
| 04 | 334.142.855 | 9.355.999.940 byte |

Il sorgente verificato carica e unisce le tabelle dei canali prima del trattamento della posa. Il payload intero è circa 8,71 GiB per posa, a fronte dei 7,50 GiB assegnati al guest della prima prova. Strutture CPL, buffer, cubi e file di lavoro sono ulteriori. Il rapporto dimensiona le colonne, mentre i contatori del guest alla fine della prova serviranno a verificare allocazioni effettive e pressione di memoria.

La lettura usa i pacchetti già predisposti e non rilegge i dati dei FITS o i dischi di lavoro aperti. Passare a conta-colonne.py la radice dei dossier e un nuovo output. Due esecuzioni hanno prodotto lo stesso SHA-256 cc6a23ff6c61a7537096d33740487920ef7b4dba5f93d8483f2c80442ee50889.
