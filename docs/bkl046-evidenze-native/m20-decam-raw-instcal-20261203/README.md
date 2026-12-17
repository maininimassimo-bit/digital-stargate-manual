# BKL-046 · M20, confronto RAW–InstCal sulle stesse esposizioni DECam

Controllo sulle quattro pose r 1292120, 1292121, 1290036 e 1290037, in due notti. Gli estratti RAW conservano i CCD N5 e N11 e sono verificati da EXPNUM, CCDNUM e checksum FITS presenti. La registrazione RAW–InstCal è verificata con regioni ad alta frequenza spaziale su entrambi gli amplificatori. Il confronto usa gli stessi punti, WCS InstCal, maschere DQ, controllo di saturazione RAW e taglio Gaia. L'overscan è sottratto per amplificatore e il guadagno proviene dal RAW. Non sono applicati flat field o calibrazione fotometrica.

| Regione | Punti comuni | Sottotessere | Scarto angolare assoluto | Spearman RAW–InstCal |
| --- | ---: | ---: | ---: | ---: |
| Centro, N5 | 314 | 16 | 0,50–0,77° | +0,991–+0,997 |
| Periferia, N11, sei zone | 164–236 per zona | 11–15 | 18,7–104,7° | +0,014–+0,900 |

Gli intervalli sono misurati dopo overscan per riga. Nelle tre zone periferiche rimanenti non ci sono punti comuni sul CCD N11 in tutte le pose. Il centro di M20 conserva la direzione del gradiente fra i due prodotti. Al centro di Orion la stessa impostazione aveva mostrato uno scarto di circa 160–163°. In periferia M20 presenta differenze più ampie e variabili. I dati esaminati provengono da programmi, epoche e versioni della pipeline differenti, quindi il confronto fra campi non isola una causa. Nessuna prova nativa o chiusura scientifica.

I sottoinsiemi FITS e il JSON dei campioni per punto sono conservati su H: e O:. L'impronta SHA‑256 del JSON `punti-DECam.json` è `03610516699fa947941c38c7bd251af0a58365b4c7314c9c92e7db68b27172aa`. Il JSON `confronto.json` conserva le mediane per sottotessera, le misure e i riscontri di registrazione.

## Riproduzione

`acquisisci.py` consulta l'archivio NOIRLab e verifica i sottoinsiemi RAW. `confronta.py` combina il fascicolo con InstCal, DQ e Gaia già archiviati, usando Python 3.12 con Astropy 7.2.0 e NumPy 2.3.5. Passare rispettivamente la directory del fascicolo e del runtime, aggiungendo per il confronto il percorso dell'archivio coordinatore BKL‑046 su H:.

