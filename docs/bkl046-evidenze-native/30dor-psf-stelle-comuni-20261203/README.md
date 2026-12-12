# BKL-046 · Fattibilità di una PSF comune a 30 Doradus

Lo script usa le quattro pose UVIS2 F656N e le due tessere DeMCELS N662 prima della sottrazione del continuo, nei pixel originali. Seleziona 362 stelle Gaia tra G 16 e 19,5 con il vicino Gaia più prossimo ad almeno 3″. Per ogni immagine conserva anche i rifiuti. Richiede DQ zero nel centro HST, segnale di picco almeno otto volte la dispersione robusta nel bordo e un fit accettabile del nucleo gaussiano circolare sopra un fondo piano.

Quarantaquattro candidati rientrano nella geometria di tutte le immagini, ma nessuno supera i controlli in tutte e sei. Quindici sono misurabili in entrambe le tessere DECam, e uno in entrambe più almeno una posa HST. Per le singole pose HST i conteggi sono 27–30, con il centro della distribuzione delle larghezze intorno a 0,07–0,08″. Le singole tessere T09 e T08 hanno rispettivamente 16 e 28 fit accettati, con larghezze tipiche intorno a 1,31″ e 1,05″. Queste larghezze derivano da campioni con selezione diversa.

La copertura geometrica da sola non basta per qualificare una PSF comune. Il fit misura il nucleo circolare, senza ali, propagazione astrometrica alla data delle pose o integrazione del modello nel singolo pixel. La PSF del prodotto con continuo sottratto non è misurata e resta aperta, insieme alla validazione del kernel. Nessuna prova PixInsight è stata eseguita.

Per riprodurre usare verifica.py con il percorso delle dipendenze Python, la cartella HST, la cartella N662, il catalogo Gaia e un nuovo output. [Confronto delle aperture](../30dor-aperture-diffuse-hst-demcels-20261203/README.md)
