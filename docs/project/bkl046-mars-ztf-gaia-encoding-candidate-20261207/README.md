# BKL-046 MARS/ZTF — codifica spettrale Gaia nel candidato PJSR v4

Gli header dei quattro XPSD già congelati dichiarano campioni a 8 bit. Il binario Gaia installato contiene il nome del campo databaseSpectrumBits. Il candidato v3 confrontava i percorsi e tre valori della griglia. Il candidato v4 controlla anche la codifica nelle due letture get-info che delimitano le 17 ricerche.

Due assemblaggi indipendenti dagli stessi sorgenti vincolati producono gli stessi byte. La simulazione mantiene i casi precedenti e rifiuta il campo mancante, il valore 16 e il passaggio da 8 a 16 dopo le ricerche. Nei tre rifiuti la sequenza termina prima di SPFC e prima di aprire la pipe. Il risultato nominale consegna entrambi i valori all'adattatore di attestazione.

L'ispezione del file di preferenze core di DSGSetup non trova valori XPSD. La constatazione riguarda quel file. La disponibilità del catalogo, i valori restituiti e l'efficacia delle curve in PixInsight richiedono ancora la prova nativa. Se la prima lettura del profilo ammesso non restituisce il Small Set, attivare i quattro file con le preferenze del processo Gaia nel profilo autorizzato e ripetere la verifica prima di SPFC. Questa procedura resta subordinata all'ammissione R4. Alla pubblicazione PixInsight era chiuso. Nessuna approvazione o chiusura scientifica.

Riferimento per le preferenze Gaia. [Tutorial PixInsight, capitolo sulla configurazione dei cataloghi](https://www.youtube.com/watch?v=5yd4BDAdycE&t=130s)
