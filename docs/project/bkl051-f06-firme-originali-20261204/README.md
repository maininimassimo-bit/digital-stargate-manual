# BKL-051 F06 · Verifica delle firme dei cinque originali di acquisizione

Il controllo ricompone il collegamento esistente tra il piano, la telemetria, i 240 XISF e i cinque originali sorgente. Verifica poi una firma Ed25519 per ogni sorgente. La firma lega ruolo, nome, dimensione e SHA-256 dell'originale allo stesso piano, alla stessa telemetria e al contesto di acquisizione. Il contesto e l'impronta del trust devono provenire dalla procedura autorizzata. Il trust mappa le chiavi pubbliche degli emittenti delle attestazioni della camera, dell'acquisizione e dell'orologio. I ruoli descrivono l'ambito attestato e sono separati dai ruoli di autorizzazione del launcher R4.

Il controllo riparte dagli originali mediante il verificatore F06 fissato. Passa a Node in pipe il rapporto appena calcolato. In DSG-Shared il caricamento Node dal percorso SMB fallisce durante la ricerca del package.json. Il wrapper esegue quindi una copia temporanea locale dei soli byte verificati dello script Node e rimuove la copia al termine. Non copia gli XISF nel processo Node. L'esecuzione riguarda il disegno congelato F06 da 240 slot.

Il comando di riproduzione del controllo riceve, in ordine, il piano, la telemetria, la cartella XISF, la cartella dei cinque documenti, il trust, il suo SHA-256 autenticato, il documento delle firme, il digest del contesto, Node e un nuovo percorso JSON di uscita.

    python -I -S -B lega-e-verifica.py PIANO TELEMETRIA XISF SORGENTI TRUST SHA256_TRUST FIRME CONTESTO_SHA256 NODE USCITA

Nel file delle firme, signatures associa i cinque nomi originali ai rispettivi valori Base64. Il verificatore costruisce i messaggi con statement e richiede JSON canonico. Nel collaudo le chiavi private sono generate in memoria e il trust risultante appartiene esclusivamente alla fixture. La prova rilegge 240 XISF sintetici e verifica cinque firme. Gli undici controlli negativi coprono sostituzione del trust, contesto, piano, telemetria, contenuto, scambio di sessione, firma con chiave di un altro ruolo, firma mancante, chiave JSON duplicata, firma malformata e log alterato su disco. Le due repliche hanno SHA-256 cc24efef66fed4693f66785f31f7324e9b4af3cc2bf25548584be35d3c80f5ce.

Il rapporto attesta le firme dei byte rispetto al trust fornito. L'attendibilità degli emittenti, l'origine fisica dei registri e il funzionamento del riferimento ottico restano da qualificare. Il controllo è complementare alla catena di acquisizione e non richiede una prenotazione R4.

[Legame precedente fra originali e slot](../bkl051-f06-catena-originali-acquisizione-20261204/README.md)
