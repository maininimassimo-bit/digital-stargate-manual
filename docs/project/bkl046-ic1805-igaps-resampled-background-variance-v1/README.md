# IC 1805 — Varianza delle somme dopo ricampionamento bilineare

Per NOISE_FLUX/3 ho usato otto pose IGAPS in r nelle visite del 2003 e 2013. Ho selezionato 227 riquadri senza sorgenti Gaia vicine, con sufficiente confidenza del rivelatore e senza residui estremi, poi ho sottratto un piano in ogni riquadro. Sei fotogrammi hanno abbastanza riquadri per le due suddivisioni. In totale 212 riquadri entrano in verifica. I riquadri delle due parità si scambiano ruolo per stimare e verificare la varianza. Le aperture di verifica hanno supporti separati.

Con spostamento di mezzo pixel su entrambi gli assi, la varianza empirica mediana delle somme 3×3 è 3,17 volte la previsione che assume indipendenza dopo il ricampionamento. Per le somme 7×7 il rapporto è 4,41. Contando i pixel d’ingresso condivisi dal kernel, l’errore relativo mediano scende dal 68,4% al 19,1% nelle somme 3×3 e dal 77,3% al 30,5% nelle somme 7×7.

Aggiungendo la covarianza misurata nei riquadri di stima, gli errori mediani salgono al 43,0% e 73,1%. Prendere la mediana delle previsioni dei singoli riquadri attenua il peggioramento, con 26,8% e 46,0%. I controlli diretti confermano il calcolo delle covarianze e il limite di ingresso bianco. Il risultato riguarda la trasferibilità della stima di covarianza in queste pose. Variabilità spaziale del cielo e del fondo rimangono possibili spiegazioni.

Il rapporto tratta la varianza dei residui nelle pose illuminate e l’effetto di un kernel bilineare applicato offline. Restano aperte la separazione fisica delle sorgenti di rumore, la ripetizione con pose indipendenti nelle stesse condizioni e la prova dell’operatore nativo. I risultati riusano riquadri tra fasi e aperture. Nessuna chiusura scientifica.
