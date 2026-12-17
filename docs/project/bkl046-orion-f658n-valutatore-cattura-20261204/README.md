# BKL-046 · Valutazione delle future catture Drizzle di Orione F658N

Il riferimento offline rilegge gli otto file XDRZ del pacchetto di Orione e applica le matrici serializzate nel verso candidato. Produce 782 misure di pixel con pesi e aree per le due fasi, separando griglia fissa e traslata e immagine quieta e sonda DQ. Per ciascun modo verifica anche un pixel con un segnale discriminante quando la maschera viene rimossa. L'effetto minimo di tale rimozione è 0,2435 su scala normalizzata. [Pacchetto di ingresso](../bkl046-orion-f658n-xdrz-traslazione-20261204/README.md)

Con l'integrazione geometrica esatta dell'area circolare i contrasti valgono +1,045102 e −1,024644 punti percentuali. La differenza massima rispetto alla quadratura archiviata è 0,00094 punti percentuali. I rapporti e lo ZIP di riferimento hanno lo stesso contenuto nelle due esecuzioni. SHA-256 dello ZIP su H: 11550f877e2de5342e92c831d730441f86ed3e430d2c32de2516902b33986ea8. [Riscontro del riferimento](riscontro-oracolo.json)

Il valutatore confronta la geometria logica, gli indirizzi dei pixel, le impronte del ritaglio e del sidecar, i valori e i pesi. Respinge una fase duplicata, una griglia spostata, un testimone o un sidecar difforme, un peso nullo, un'uscita mancante e i campioni misurati col pixel DQ ignorato. Respinge la presentazione della replica come cattura nativa. [Collaudo](collaudo.json)

Per una cattura reale occorre associare gli otto output al testimone di direzione, origine e indirizzamento DQ, e ottenere le due impronte da una fonte di evidenza indipendente. Il valutatore usa queste impronte per la corrispondenza dei file. Il risultato numerico conserva il proprio perimetro e l'esecuzione rimane soggetta ad ammissione R4.
