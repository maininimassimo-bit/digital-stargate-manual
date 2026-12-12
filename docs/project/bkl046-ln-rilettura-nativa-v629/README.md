# BKL-046 — LocalNormalization, rilettura degli XISF nativi

La rilettura offline verifica due archivi di prove eseguite con PixInsight build 1706. Il verificatore controlla lo SHA-256 dei due ZIP e dei 5.552 artefatti elencati nei manifest. Legge direttamente i blocchi Float64 degli XISF monocanale, li confronta bit per bit con gli export nativi JSON e ricalcola il flusso di apertura con i pesi archiviati.

| Serie | Output XISF verificati | Campi con entrambi i metodi riusciti | Campi con il solo multiscale riuscito |
| --- | ---: | ---: | ---: |
| Rumore gaussiano | 480 | 162 / 240 | 78 / 240 |
| Rumore fotonico, con e senza rumore di lettura | 480 | 240 / 240 | 0 / 240 |

Tutti i 62.914.560 campioni coincidono con gli export e tutti i 960 flussi concordano con le ricevute entro 1e-11. Nei 78 tentativi gaussiani con ritorno falso, l'XISF salvato coincide bit per bit con il target di ingresso. Nel sottoinsieme di verifica con sigma 0,003, PSF fallisce su tutti i 64 campi e multiscale riesce su tutti i 64.

Il confronto è appaiato per campo. La serie usa una sola morfologia di scena e questa rilettura dimostra la coerenza degli artefatti e i comportamenti osservati in quei regimi. La validazione su morfologie e condizioni operative distinte rimane aperta. Nessuna nuova esecuzione nativa.

Il verificatore usa Python 3.11 o successivo e la libreria standard. Passare la cartella storica che contiene le due sottocartelle degli archivi e il percorso di un nuovo file JSON di uscita.

[Rapporto completo](riscontro.json) · [Verificatore](verifica.py)
