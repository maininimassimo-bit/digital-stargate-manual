# Custodia delle ricevute F06 durante il rilascio R4

Il collaudo usa il codice esatto del candidato e tre file testimone. Sotto custodia, Windows ha negato la rinomina del padre, della radice dell’archivio e della cartella dell’operazione. L’apertura in scrittura del payload già attestato ha restituito Win32 32. Con la DACL ereditata, il token ordinario ha comunque potuto creare un file aggiuntivo nella cartella dell’operazione mentre i tre membri erano aperti.

In una seconda replica la cartella dell’operazione ha ricevuto una DACL protetta alla creazione. Il lettore con token ristretto ha ricevuto Win32 5 tentando di aggiungere un file durante la custodia. Al termine ha conservato lettura ed elenco e non ha ottenuto diritti di creazione, eliminazione o modifica della DACL. Il token ordinario ha scritto in una cartella sorella.

I risultati qualificano in replica la separazione fra la cartella con le ricevute e lo spazio di lavoro. Per adottarla su O: occorre qualificare i ruoli reali che creano, popolano e verificano la cartella dell’operazione. In particolare, il collaudo distingue il lettore ristretto dal proprietario della replica. Il candidato e l’archivio canonico restano invariati.
