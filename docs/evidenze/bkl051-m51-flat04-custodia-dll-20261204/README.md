# BKL-051 FLAT04 — Ricerca di copie delle DLL

Il controllo ha cercato 15 nomi di DLL ricavati dalle tabelle PE degli eseguibili storici. Ha letto il catalogo dei membri di 171 ZIP e 2.696 manifest o indici JSON riconoscibili. Negli ZIP al primo livello non è emerso un membro con un nome corrispondente. Nei manifest letti non è emerso un riferimento a tali nomi.

Il runtime Codex oggi installato nella VM contiene python312.dll e vcruntime140.dll. Le loro impronte sono registrate come riferimenti della VM corrente. Manca una fonte storica che le colleghi al runtime di FLAT04. Il controllo lascia fuori gli archivi annidati e i membri con nomi opachi privi di un indice che li identifichi.

Per ricostruire l'ambiente storico resta da reperire una copia della distribuzione PixInsight build 1706 e del runtime Python storico con le librerie, o una distinta attendibile che ne consenta la verifica. Nessun programma storico è stato caricato o avviato.
