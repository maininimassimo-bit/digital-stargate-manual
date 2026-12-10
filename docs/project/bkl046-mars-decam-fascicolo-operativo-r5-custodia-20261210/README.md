# Fascicolo DECam R5 con custodia del firmatario corretta

ARB ha rilevato che il firmatario non poteva leggere il record di acquisizione e che il seriale NTFS scritto nella propria policy proveniva dal runtime sbagliato.

Nel nuovo fascicolo il token del firmatario ha lettura limitata alla directory delle acquisizioni e accesso ai soli attributi della directory delle azioni. La policy di emissione usa l'identità riletta da Node, dopo averla confrontata con quella riletta da Python.

Su DSG‑Shared, la replica ha verificato la matrice di accesso del SID ristretto, il lettore di acquisizione effettivo e il rifiuto del riuso da parte del firmatario estratto dall'archivio. Il servizio non è stato avviato.

- Manifest operativo `0ef207e89ff3d6b4b7e61a50c2568a1cf64756e1fd9c5c0ff9a3e9ba607d8a43`
- Manifest interno `e5071e460397f82f7910b331d837b5aaae555db2bee861bc632f6b090a9693a8`

Il fascicolo precedente è stato respinto da ARB. Resta da realizzare l'emissione produttiva delle ricevute per i due manifest e da ripetere la revisione sul pacchetto aggiornato.
