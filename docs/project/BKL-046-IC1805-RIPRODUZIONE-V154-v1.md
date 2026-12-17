# BKL-046 — Riproduzione v154 dagli ingressi originali di IC 1805

DSG-Shared ha rigenerato le 3.528 misure dagli ingressi originali conservati su H fisico. Il replay parte dal codice archiviato, da pose RAW rileggibili e da dipendenze fissate per SHA-256. La ripetizione con cache Python vuota ha riprodotto il rapporto storico byte per byte, comprese le 504 misure corrispondenti alla baseline v153.

Il rapporto ricalcolato ha SHA-256 `ebed426f593976a9ada594d1e07e7d9b5b7ad881e743a10626ab467f7556245a`. La ricevuta del replay ha SHA-256 `e680815a4d240f53ca5d72e0c1d69efeba9cca2711b3dfe3f90698264ea40140`. Il manifesto che vincola interprete, quattro sorgenti ausiliari e 2.407 file di libreria ha SHA-256 `9cc01810a673d23035a898796458f0a9590cc70b509e942a7c1d0f44f3ae2ae2`. Il fascicolo `BKL046-IC1805-v154-riproduzione-v1.zip` è stato riletto su H fisico e tutti i 2.418 membri sono stati verificati. SHA-256 del fascicolo `d7042a2135c260d7e28e24bdae4b746717756ec74314a3873be27efe08f00acd`.

A 128 ADU il piano rientra nel 5% in 16 casi su 504 con maschera ricalcolata e in 144 su 504 con maschera fissata dopo l'iniezione. Nei 72 casi del profilo largo centrale non viene rilevata alcuna cella contaminata. I conteggi derivano da iniezioni digitali su pose reali di un solo campo. La riproduzione documenta la dipendenza dalla forma e dal supporto della maschera. Per valutare il trasferimento servono un campo ottico indipendente e il collaudo con PixInsight. Questa esecuzione registra zero avvii di PixInsight e zero chiusure scientifiche.

[Rapporto storico v154](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/42cb18814042e2a3e56dd85894051c28e6207dbe)
