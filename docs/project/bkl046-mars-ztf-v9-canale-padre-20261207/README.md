# BKL-046 MARS/ZTF v9, canale del padre ammesso

Il canale locale si deriva dai dati R4 e dalla prova di consumo dell'iscrizione. Client e servizio controllano PID e sessione del padre ammesso. Il percorso di produzione richiede un testimone del servizio in Sessione 0 e l'identita ristretta del firmatario. Il controllore verifica la stessa impronta del consumo anche prima del rilascio R4.

In replica, i processi reali hanno rifiutato il padre diverso su entrambi i lati e il firmatario fuori Sessione 0. Le richieste respinte non hanno letto il vault. La finestra Qt testimone ha confermato il rilascio R4 ordinario in replica e la conservazione del blocco con un'impronta di consumo diversa. La prova della finestra usa firme effimere e una trascrizione sintetica.

Il manifesto congela 82 file. I punti di ingresso per il padre scientifico e il servizio restano da collaudare insieme con il token SCM ristretto, le chiavi attestate e il launcher completo. Nessuna ammissione canonica o chiusura scientifica.
