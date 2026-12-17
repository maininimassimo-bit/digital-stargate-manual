# BKL-046 · Identità Windows e custode R4 con Python del firmatario

Due esecuzioni su DSG-Shared hanno restituito il rapporto SHA-256 ee06dc83d54c9c03858173620d6b13d22806d69e6b3d358318b9dceb75cf8f10. È stato usato il primo dei due descrittori rigenerati. Il custode esegue il codice R4 verificato e lo scanner effettivo con un registro temporaneo. Il padre testimone esegue la funzione originale che scrive su FD3 la propria identità Windows. L'associazione confronta PID, PID del chiamante e FILETIME completo con il record prodotto dal custode.

Con exit 0 e un frame terminale sintetico, il custode rilascia la prenotazione temporanea, produce la ricevuta e rimuove il record attivo. Con exit 37 il client respinge il rilascio, il record attivo resta nel registro temporaneo e la ricevuta è assente. I file e lock di produzione non partecipano alla prova.

Riproduzione su DSG-Shared con Node e `collauda.cjs`. Il codice legge la prima candidata e i file statici R4 con le impronte fissate. Restano da verificare la catena scientifica completa, il contratto dei frame terminali reali, le revisioni ARB/RQ applicabili e l'ammissione reale. PixInsight chiuso.