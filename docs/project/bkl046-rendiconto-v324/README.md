# BKL-046 · Conoscenza e rendiconto v324

La v324 associa 684 casi MUSE coincidenti fra continuo e profili di prova e conserva i risultati delle differenze fra visite, con esclusioni e astensioni. Integra anche i controlli sulle pose scure ASI2600MC e Canon. Le fonti sono state rilette dai commit immutabili in `fonti.json`.

I due sensori concordano sulla necessità di propagare i pesi di ingresso condivisi nel ricampionamento bilineare. Per MUSE il confronto tra visite conserva escursioni sopra il livello nominale anche dopo la correzione. Queste evidenze circoscritte lasciano aperto NOISE_FLUX/3. I 25 assi scientifici e i 19 criteri finali restano aperti.

Per riprodurre, salvare gli oggetti di `fonti.json` in `fonti/<chiave>.json` e avviare `consolida.py` con la directory del fascicolo e un nuovo percorso di uscita. L’archivio locale conserva anche gli ingressi verificati.