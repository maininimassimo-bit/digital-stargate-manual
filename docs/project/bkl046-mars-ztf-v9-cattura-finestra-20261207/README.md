# BKL-046 MARS ZTF v9 — cattura del supervisore

Il supervisore cattura la sola finestra nativa attribuita al PID, al FILETIME di creazione e alla sessione del processo originale. Il worker apre il proprio handle di verifica, controlla proprietario, titolo, classe, visibilità, geometria e unicità della finestra prima e dopo PrintWindow. La chiamata è limitata a quattro secondi. Il frame PNG custodito in memoria viene associato alla richiesta e alla prenotazione prima di consumare il permesso di chiusura. Le riletture verificano ancora l'identità della finestra. Il componente non usa la cattura dell'intero desktop.

Su DSG-Shared il collaudo ha usato due finestre Qt reali e ha respinto una finestra di un altro PID, un FILETIME diverso e un titolo alterato. Focus e posizione del puntatore coincidevano ai due rilevamenti. La prova della catena di chiusura ha usato il PNG prodotto dal supervisore e ha verificato l'uscita del solo testimone. I frame di prova sono rimasti temporanei.

La compatibilità con il rendering della finestra reale di PixInsight resta da confermare in una prova ammessa. Nessun avvio PixInsight e nessuna operazione di rilascio sul registro canonico.
