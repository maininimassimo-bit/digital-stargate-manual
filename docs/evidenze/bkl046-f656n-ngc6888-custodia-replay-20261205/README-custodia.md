# BKL-046 · NGC 6888 · custodia degli esiti

L'avvio usa un disco QCOW2 di lavoro con capacità virtuale di 20 GiB,
separato dagli originali e dalla base Debian verificata. Richiede
capacità locale e memoria disponibili e assenza di guest QEMU attivi.
Il guest opera senza scheda di rete e scrive i rapporti su un disco
separato. L'estrattore accetta soltanto i file previsti, calcola le
impronte, verifica le versioni e richiede quattro esiti completi se
il guest restituisce codice zero. I conteggi per chip sono limitati
alla superficie effettiva del rivelatore e devono essere coerenti.

Due collaudi sintetici hanno prodotto lo stesso SHA-256
bf5887a7c56a90a4fa2ef408c2b409cc091f2400aa703ecf6cae378ec60bb31c.
Coprono esito completo, conteggi incoerenti, esito positivo parziale,
errore con esiti parziali, tentativo di percorso esterno e versione
difforme. La sintassi di PowerShell e Bash è stata verificata.
L'accettazione dell'artefatto dimostra la coerenza dei rapporti
trasportati. Le differenze scientifiche richiedono l'esecuzione effettiva
e il confronto nelle condizioni dichiarate dal protocollo.
