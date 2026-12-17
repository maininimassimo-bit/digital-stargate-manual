# BKL-046 MARS/ZTF — custodia e rilettura della baseline SPFC

Il padre riserva la destinazione XISF per il campo della prenotazione e acquisisce il file in sola lettura dopo il salvataggio. Il codice PJSR richiede la custodia prima della rilettura. Il padre confronta ordine delle operazioni, impostazioni SPFC e proprietà rilette dal figlio, poi verifica autonomamente le sette proprietà nello XISF. Il controllo riusa il lettore SPFC e la custodia già presenti nella replica v9. La baseline diventa disponibile al controllo precedente MARS solo dopo la verifica. Gli handle restano disponibili al padre fino all'uscita provata del processo originale.

Il banco Python verifica la custodia Windows con XISF generati per Orion e M20. Include collisione, prenotazione persa, impostazione di tipo errata e discrepanze tra valori dichiarati, riletti e serializzati. Il banco JavaScript verifica l'ordine degli hook e il rifiuto di una ricevuta con una baseline diversa. Il supervisore degli hook JavaScript è simulato. I test verificano metadata e custodia, con stadi SPFC e MARS ancora di laboratorio.

Restano da collegare gli hook al supervisore operativo nella sessione PixInsight, verificare gli stadi nativi e completare SCM, le revisioni ARB e RQ e l'ammissione R4 per il pacchetto completo.
