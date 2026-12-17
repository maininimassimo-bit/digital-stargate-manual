# BKL-046 · ZTF, sensibilità della griglia di fondo a fase e scala

Il controllo usa i FITS ZTF science e DQ delle pose Orion e M20 e rilegge le posizioni fissate nell'oracolo a scala fissa. Inietta sulle immagini reali un fondo sinusoidale da 64 DN di ampiezza, lungo x oppure y, con periodi di 64, 128 e 512 pixel e due fasi. Il controllo misura l'escursione P95−P05 delle mediane di riquadro rispetto all'escursione del profilo iniettato. Le maschere sono determinate dalla posa originale e restano comuni.

A 64 pixel di periodo la griglia originale rileva dal 3,7% al 10,0% dell'escursione. Quattro griglie sfalsate di 0, 16, 32 e 48 pixel, lungo l'asse del segnale, recuperano il 72,1%. A 128 pixel il minimo nelle fasi provate sale dal 5,0% al 93,4%. A 512 pixel le quattro griglie recuperano almeno il 99,2%. Tutte le griglie mantengono copertura dei 16 settori originali. I riquadri sfalsati si sovrappongono e non costituiscono campioni indipendenti.

Con il fondo sintetico di periodo 64 pixel, il 95º percentile della variazione assoluta di flusso stellare arriva al 3,74% in Orion e al 14,12% in M20. Anche a 512 pixel il massimo tra assi e fasi è 0,34% in Orion e 1,42% in M20. Su queste pose l'oracolo stellare risponde in parte alla struttura del fondo senza alcun guadagno moltiplicativo iniettato.

Per il futuro confronto MARS questi risultati motivano la verifica della risposta a più scale e fasi prima di interpretare una variazione stellare o un fondo apparentemente piatto. Non stabiliscono soglie d'accettazione. La griglia a quattro fasi resta una candidata su iniezioni note. Nessun avvio PixInsight e nessuna chiusura scientifica. [Controllo fotometrico ZTF](../mars-ztf-xp-colore-posizione-20261203/README.md)

Riproduzione con verifica.py, dipendenze Python, directory dei FITS, acquisizione.json, riscontro.json dell'oracolo a scala fissa, misura.py originale, protocollo.json e un nuovo output.
