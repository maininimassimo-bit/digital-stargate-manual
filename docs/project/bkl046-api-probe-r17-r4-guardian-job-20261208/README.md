# BKL-046 · R17-01 · Job Object detenuto dal custode R4

Il banco riusa il coordinatore R18 R2, l'acquisizione effettiva del lock e il trasferimento della custodia originale BIND_ORIGINAL su una replica NTFS. Il custode crea il Job Object senza nome con KILL_ON_JOB_CLOSE. Accanto al pacchetto di custodia, un adattatore di replica duplica nel padre l'handle del job con diritti di assegnazione e query. Il padre crea il testimone sospeso con l'attributo JOB_LIST, verifica l'appartenenza e restituisce il controllo esclusivo al custode chiudendo il suo handle temporaneo prima del controllo di vita e della ripresa. Vengono preservati PID, FILETIME e l'handle originale.

| Scenario | Testimone ripreso | Effetto osservato | Uscita ordinaria idonea |
| --- | --- | --- | --- |
| Custode vivo | Sì | Sì | Sì |
| Custode perso con handle temporaneo ancora aperto | No | No | No |
| Custode perso dopo la chiusura dell'handle temporaneo, prima della ripresa | No | No | No |
| Custode perso dopo la ripresa, prima dell'apertura della barriera | Sì | No | No |

Nel caso di perdita prima della chiusura dell'handle temporaneo, il testimone rimaneva vivo e sospeso finché il padre teneva quell'handle. La chiusura ha fatto terminare il testimone e il controllo del custode ha respinto la ripresa. Nei tre casi di perdita l'uscita osservata aveva codice zero. Il banco richiede custode vivo e ripresa effettuata oltre al codice e rifiuta l'idoneità in tutti e tre i casi. Ai punti di contesa, le dodici richieste BKL-046, BKL-049 e BKL-051 sono state respinte. I tre record di replica sono stati verificati per identità NTFS e SHA-256 e sono rimasti intatti. Nessuna ricevuta di rilascio è stata scritta.

L'adattatore modifica il solo pacchetto di trasferimento nella replica. La sequenza reale Node/Python FD4/FD5, gli handle di supervisione e la verifica UI vanno ricomposti e revisionati prima di usare questa forma in produzione. Il banco controlla quattro interleaving espliciti. La finestra interna a CreateProcessW e la perdita del padre mentre il custode è ancora vivo richiedono prove distinte. Gli effetti già avviati prima della perdita non sono esercitati. Nessuna richiesta di ammissione canonica e PixInsight chiuso.

Ripetere da archivio estratto con Python, su DSG-Shared e con un nome di riscontro assente:

    python -I -S -B collauda.py replica.json O:\dsg-shared-runtime-v3
