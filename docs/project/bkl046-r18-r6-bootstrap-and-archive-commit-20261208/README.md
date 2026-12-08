# BKL-046 · Bootstrap R18 R6 e marcatore di commit dell’archivio

## R6 congelata

Soggetto 1a1184bc80ff7c7b79cc7742042ab775ecae1d0281c0c61bdf82bb29dae1c75f. Entrambi i descrittori sono stati preparati con 78 pin, 30 moduli Python, un vero CLI del custode e l’handoff Job FD4/FD5 in replica. Il testimone ha verificato il permesso, usato l’identità originale e restituito il codice 0. Le prenotazioni isolate sono rimaste trattenute. Il banco ha usato firme effimere e un eseguibile testimone.

ARB ha verificato i 21 pin e ha giudicato coerente il delta del custode con la semantica candidata. Ha mantenuto bloccato il launcher completo per due rilievi. Il processo Node conservava una prova modificabile e la rinomina poteva esporre un archivio prima della verifica definitiva. La correzione della custodia Node è collaudata nel commit 7a02fec0fa941aee3b1becf52f26975332465c42 e resta da integrare nel prossimo soggetto completo.

## Proposta per il commit dell’archivio

La directory nominata è un contenitore fino alla pubblicazione del marcatore. La candidata verifica gli identificativi e i byte dei due membri dopo la rinomina, li tiene aperti con scrittura e cancellazione incompatibili e pubblica il marcatore con una singola rinomina senza sovrascrittura. Il custode esige tutti e tre i file, controlla il marcatore contro la prova originale e vincola quella stessa prova alla ricevuta di rilascio. Una directory visibile o un marcatore isolato senza la prova del padre originale e la ricevuta verificata sono evidenze da conservare per la riconciliazione. Non autorizzano una nuova ammissione.

Sette casi nella replica NTFS coprono il percorso valido, lo scambio a byte uguali, due fermate prima del commit, la risposta persa dopo il commit, il marcatore rimosso e il marcatore alterato. Nel caso valido il rilascio sul registro isolato ha persistito la prova esatta ed è stato verificato che active.json fosse assente. I tentativi di aprire il file per scrittura o cancellazione al commit sono stati respinti.

Per riprodurre usare node bootstrap-r6/collauda.cjs su DSG-Shared per entrambi i descrittori, oppure Python isolato con marcatore/collauda.py e un percorso JSON assente per la replica NTFS. I percorsi di partenza e le impronte del runtime figurano nei banchi. Il marcatore e il canale corretto attendono integrazione e revisione del launcher completo. Nessun accesso al registro canonico, nessuna ammissione reale, nessun avvio PixInsight.