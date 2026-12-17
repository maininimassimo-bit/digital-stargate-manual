# BKL-046 · Rendiconto v300

Il rendiconto collega all'asse NOISE_FLUX/3 la verifica di trasferimento della scala di rumore ZTF M20. Cinque coppie su dieci notti distinte condividono 332 posizioni di fondo fra i metodi. La calibrazione empirica migliora quattro coppie su cinque su entrambe le griglie con propagazione completa e pesi inversi alla varianza degli ingressi. Il modello diagonale corretto migliora cinque su cinque nella medesima configurazione. Il criterio riguarda la scala complessiva del fondo e lascia aperte la covarianza per posizione e la riproduzione nativa.

Restano aperti 25 assi scientifici in sette famiglie e 19 criteri Owner. Le dipendenze operative e di consegna restano quelle del rendiconto v299. Il costruttore verifica le tre fonti sull'impronta, ricostruisce il rendiconto v299 invertendo la modifica e produce due file riprodotti byte per byte.

Per riprodurre, salvare in fonti/<chiave>.json i tre file del commit e del percorso indicati in fonti.json sotto docs/project, quindi eseguire consolida.py con la cartella del pacchetto e una cartella di destinazione inesistente.