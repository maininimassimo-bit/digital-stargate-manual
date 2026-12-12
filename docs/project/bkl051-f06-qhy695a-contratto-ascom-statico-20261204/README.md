# BKL-051 F06 · Contratto statico ASCOM della QHY695A

Sono state lette le tabelle PE, CLR e CIL dei tre connettori del pacchetto beta QHY 2026-06-03. I tre dichiarano ASCOM.DeviceInterface.ICameraV3 e riferimenti ASCOM versione assembly 6.0.0.0. Per ciascun connettore, tutti i 34 nomi importati sono presenti tra i 328 export nominati dell'SDK x64 associato. Le tre DLL SDK x64 hanno la stessa impronta. La lettura non ha eseguito o registrato alcun connettore. [Interfaccia ASCOM ICameraV3](https://ascom-standards.org/library/html/T_ASCOM_Common_DeviceInterfaces_ICameraV3.htm)

Il codice dei setter Gain e Offset raggiunge SetQHYCCDParam con i rispettivi identificativi SDK 6 e 7. Sono presenti anche i percorsi per connessione, temperatura, raffreddamento, binning, esposizione, stato immagine e lettura dei dati. Le chiamate dichiarate lasciano da verificare disponibilità e lettura di ritorno sulla 695A-M per gain 15, offset 132, binning 1×1 e setpoint −10 °C.

In tutti e tre gli assembly, LastExposureStartTime controlla cameraImageReady. Dopo che l'immagine è pronta, restituisce DateTime.UtcNow letto al momento della richiesta, formattato a risoluzione di un secondo. Non legge un timestamp memorizzato all'inizio della posa o dall'SDK. Il valore non può attestare gli eventi monotoni richiesti da F06. LastExposureDuration legge invece un valore mantenuto dal driver e resta da confrontare con gli eventi realmente osservati.

Per qualificare F06 servono registri monotoni originali e una verifica indipendente dell'errore sui confini delle pose. Gli istanti di chiamata all'host possono essere registrati come tali. Il legame con l'inizio e la fine dell'esposizione fisica richiede riscontro sul dispositivo o sulla telemetria di riferimento prevista dal disegno.

I due rapporti coincidono byte per byte con SHA-256 27e561168e8ee8aa517e09b3b5f4f74976381acebc4b0ba1508c820c0b673c40. Nessuna acquisizione fisica, registrazione ASCOM, chiusura scientifica o richiesta R4.

[Catena degli originali di acquisizione F06](../bkl051-f06-catena-originali-acquisizione-20261204/README.md)
