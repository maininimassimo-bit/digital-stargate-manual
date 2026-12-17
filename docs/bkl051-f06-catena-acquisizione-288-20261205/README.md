# BKL-051 F06 · Catena di verifica integrata per la proposta a 288 pose

Il controllo usa lo stesso CSV e gli stessi byte di telemetria per associare gli XISF agli intervalli dichiarati dal monitor indipendente. Rilegge i due file originali del monitor e confronta le impronte registrate. Richiede che l'intero intervallo di durata e tutte le 48 pause fra posa precedente e primo target rientrino nelle tolleranze e nelle bande del piano fornito.

Due repliche sintetiche hanno verificato 288 XISF e 48 pause con rapporto identico. Il banco ha respinto una pausa il cui centro era sul limite ma il cui intervallo lo superava, e l'alterazione dei byte di un file del monitor.

L'interfaccia riceve CSV, piano dei parametri, telemetria, evidenze temporali, cartella XISF, cartella con i documenti sorgente e i due file del monitor, e rapporto nuovo. I limiti --tolerance-us e --rate-error-ppm provengono dal piano revisionato. Il controllo lega i byte dichiarati ma la provenienza del monitor, la firma delle attestazioni e le misure fisiche necessitano ancora della qualifica su camera. Il piano congelato è invariato. Nessuna ammissione.
