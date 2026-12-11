# BKL-046 — Sensibilità del contrasto al fondo comune di 30 Doradus

La prova ripete integralmente il precedente confronto WFPC2, WFC3 e DeMCELS. L'apertura scientifica resta fissa. Il fondo viene stimato sugli stessi punti dell'anello per ciascuna immagine, con mediana o piano affine. Si confrontano l'anello intero e quattro omissioni di quadrante. I due raggi e le 11 coppie WFC3 verificabili insistono sullo stesso centro MUSE (224, 288).

| Anello usato nella stima | Casi con supporto sufficiente | Casi che mantengono HST positivo e entrambe le tessere DeMCELS negative |
| --- | ---: | ---: |
| Intero | 22/22 | 22/22 con entrambi gli stimatori |
| Senza il quadrante x negativo, y negativo | 22/22 | 22/22 con entrambi gli stimatori |
| Senza il quadrante x negativo, y positivo | 22/22 | 0/22 con entrambi gli stimatori |
| Senza uno dei due quadranti a x positivo | 0/44 | Esclusi dalla regola del 50% |

Quando si omette il quadrante con x negativo e y positivo, il contrasto di T09 diventa positivo e T08 resta negativo con entrambi gli stimatori. Le 88 misure HST rimangono positive con la mediana e diventano negative con il piano. Il piano riduce il valore assoluto del residuo mediano sui punti dell'anello lasciati fuori in 114 confronti immagine–caso su 132 per la prima omissione misurabile e in 22 su 132 per l'altra. I conteggi condividono pixel ed esposizioni, e documentano la dipendenza dalla scelta della regione di fondo.

La prova verifica l'invarianza del piano all'aggiunta di un gradiente affine controllato. Restano aperti il confronto con PSF misurate, il trasferimento ad altre aperture e la verifica nativa. Due esecuzioni hanno prodotto lo stesso JSON. Il programma richiede il runtime con NumPy e Astropy, la directory dei pacchetti SciPy, la radice dell'archivio coordinatore e un nuovo percorso di uscita.