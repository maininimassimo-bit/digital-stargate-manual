# BKL-051 F06 · Collegamento delle 240 pose ai file originali

Prima di analizzare i pixel, lega-originali.py associa ciascuno slot congelato all'XISF acquisito, con il nome effettivo, l'impronta integrale e l'impronta dell'header. Ordina il CSV per sessione, numero di blocco e numero di posa. In questo modo le righe per i controlli di riconnessione vengono lette nella sessione a cui appartengono anche quando nel CSV appaiono dopo i blocchi di entrambe le sessioni. L'ordine dichiarato dalla telemetria deve corrispondere al disegno originale. Il verificatore XISF già fissato esegue il controllo completo di pose, impostazioni, orari e byte.

Eseguire il comando seguente con il percorso al piano, alla telemetria, agli XISF, ai cinque documenti sorgente e a un nuovo file di uscita.

    python -I -S -B lega-originali.py PIANO TELEMETRIA XISF SORGENTI RISCONTRO.json

Su K il file va tenuto accanto alle directory che contengono il disegno, il CSV e il verificatore XISF, come nel fascicolo. Conservare separatamente gli originali dei documenti con i loro nomi. Nella directory SORGENTI usarne copie byte per byte con questi nomi:

- camera-attestation.original per l'attestazione di identità della camera.
- session-1-acquisition.original e session-2-acquisition.original per i due log di acquisizione.
- session-1-clock.original e session-2-clock.original per le due attestazioni temporali.

Sono verificati i byte, il collegamento ai pin dichiarati e la distinzione dei cinque oggetti. La verifica dell'emittente, della firma e della provenienza fisica resta a carico della procedura di acquisizione. Il rapporto riporta esplicitamente lo stato di queste verifiche.

Due esecuzioni con le serie XISF sintetiche già conservate hanno prodotto rapporti byte-identici. Entrambe hanno riletto 240 originali sintetici, 240 header e cinque record sorgente. I controlli negativi respingono un log sostituito, un'attestazione temporale riutilizzata, un blocco riordinato, il CSV alterato e una posa mancante. [Riscontro](riscontro.json)
