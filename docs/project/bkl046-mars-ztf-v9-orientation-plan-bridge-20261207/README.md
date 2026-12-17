# BKL-046 MARS ZTF v9 — Ingresso della sonda nel firmatario del piano

L'ingresso del firmatario di produzione chiama il verificatore della sonda
in un processo Python isolato. I byte della distribuzione e dell'eseguibile
vengono verificati e trattenuti. Il firmatario richiede le impronte approvate
del layout e della sua provenienza. Prima di leggere la chiave ricalcola
entrambi dal registro R4 canonico e dalla sonda rilasciata. Il piano
scientifico usa una prenotazione distinta.

La replica usa realmente una finestra Qt, una firma operatore di prova e
DPAPI locale. Il layout ricavato dalla replica ha alimentato il firmatario
di prova e due lettori indipendenti. Layout, provenienza e richiesta alterati
sono stati respinti. La configurazione protetta del servizio e il percorso
reale dal registro canonico restano da qualificare.
