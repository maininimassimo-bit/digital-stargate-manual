# BKL-046 · Correzione del segnale di riga sottratto da VPHAS+ r

La prova mantiene le due medie a supporto fisso e i coefficienti del continuo già stimati per quadrante. Divide il residuo per 1 − c k, con c pendenza NB_659 per ADU r del quadrante e k risposta relativa della riga in r per ADU di riga in NB_659. L'ipotesi centrale usa il punto medio dell'intervallo simulato e viene scelta prima di leggere le ampiezze o gli esiti delle iniezioni. Sono conservati i due estremi e il controllo con correzione nulla. Tutti i risultati precedenti sono stati riprodotti caso per caso.

Nei 136 casi misurabili con riga in r, la correzione centrale porta l'errore L2 all'1,24–1,80% e rispetta la tolleranza diagnostica del 5% su tutte e tre le metriche. Senza la correzione, gli stessi casi hanno errore 9,5–16,3% e nessuno passa le tre metriche. Nei 68 casi di controllo in cui r non contiene riga, applicare la correzione centrale sovrastima invece il segnale dell'11,9–17,3%.

La correzione può amplificare anche la struttura residua del continuo. Nei casi a colore variabile, il massimo dell'errore L2 del solo continuo passa da 1,59 a 1,85 volte la norma L2 della riga iniettata. Il test dimostra il recupero del segnale noto entro l'intervallo di risposta assunto, su supporto fisso. Non qualifica una misura di flusso sul cielo. Restano da verificare la risposta effettiva dei CCD, la separazione spettrale e la stabilità del continuo. Gli 84 casi senza copertura minima restano senza misura. Due esecuzioni hanno dato gli stessi byte.

Per riprodurre usare `python -I -S -B correggi.py <radice-fonti-BKL046> <scratch> <cartella-FITS-VPHAS> <riscontro-nuovo.json>`.

- [Confronto fra media e mediana](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/7919251a79adb1af50ec4811b2b1287ef5de1cbc)
- [Intervallo di risposta spettrale](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/e52633fcb448cd734aef44c6bdb2401c59d6f89d)
