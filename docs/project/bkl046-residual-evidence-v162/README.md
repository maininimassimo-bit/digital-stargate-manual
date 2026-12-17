# BKL-046 · Compatibilità simultanea dei vincoli Float32 in Primary2048

Nei 64 casi storici Primary2048, 63 contenevano almeno uno dei 580 scarti oltre il 5%. Il calcolo post hoc ha ripreso i due rapporti fissati e decodificato esattamente le parole Float32 già registrate. Vincola ogni indirizzo di campione a un unico significando intero nel suo esponente osservato e conserva il riferimento razionale e la soglia originali.

I 407 confronti ammissibili singolarmente formano 353 coppie disgiunte, con 54 coppie vincolate da due confronti. Tutti e 407 sono simultaneamente ammissibili nel modello. Su 350 coppie basta un cambiamento di al massimo 1 ULP per campione. Le altre tre richiedono 2 ULP. Un secondo calcolo per intersezione di intervalli conferma il risultato della risoluzione dei vincoli.

Gli altri 173 confronti restano matematicamente impossibili a esponente osservato. Tutti i 580 fallimenti nativi rimangono nel registro. L'esistenza di valori alternativi riguarda i soli testimoni selezionati e lascia aperta la realizzabilità in PixInsight, la compatibilità con gli endpoint già conformi e la verifica scientifica. Il prossimo controllo è misurare l'effetto dei cambiamenti ipotetici sugli altri selettori che leggono gli stessi campioni.

Nessuna nuova prova PixInsight, nessuna ammissione e nessuna chiusura scientifica.
