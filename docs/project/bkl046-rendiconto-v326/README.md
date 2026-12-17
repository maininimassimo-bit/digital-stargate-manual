# BKL-046 · Conoscenza e rendiconto v326

La v326 consolida quattro verifiche ACS di N11B su pesi ERR, fasi subpixel, lacune controllate e fotometria sintetica. Consolida inoltre due prove del modello locale. Nella verifica di rappresentazioni equivalenti, il consolidatore conferma che gli esiti deterministici attesi coincidono in tutti i 33 confronti appaiati per seed. Il modello cambia etichetta in 15 confronti.

Il rendiconto aggiorna le evidenze di CFA_DITHER_DRIZZLE/2 e /3 e di VERSION_BACKEND/1, /2 e /3. I 25 assi scientifici e i 19 criteri finali restano aperti. Le prove N11B usano un motore offline e quelle IA usano casi già noti.

Per riprodurre, salvare gli oggetti di `fonti.json` in `fonti/<chiave>.json` e avviare `consolida.py` con la directory del fascicolo e un nuovo percorso di uscita. L’archivio locale conserva anche gli ingressi verificati.