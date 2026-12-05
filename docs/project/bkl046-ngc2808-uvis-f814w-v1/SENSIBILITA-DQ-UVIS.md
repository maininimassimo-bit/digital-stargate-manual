# BKL-046 · Sensibilità al flag DQ 4096 su WFC3/UVIS

Il confronto riproduce esattamente le astrometrie già accettate delle quattro pose F814W della visita 05 di GO‑11665. Nei confronti con centroidi brevi rifiutati, il controllo della finestra del picco ha indicato 42 rifiuti su 52 verifiche sorgente–posa breve. In 30 rifiuti è presente DQ 4096. Dei 52 casi con supporto comune insufficiente, 27 supererebbero quel singolo controllo se si escludesse DQ 4096 dalle quattro pose, a centraggio invariato.

L'esperimento ha ricalcolato i centroidi e il supporto con due varianti. Ignorando in memoria il solo bit 4096 nelle pose da 50 s, nessun confronto risulta misurabile. Ignorando lo stesso bit in tutte e quattro le pose, 24 confronti misurabili rispettano il 5% con entrambi i riferimenti e le due stime del fondo. Le 12 stelle distinte compaiono in ciascuna delle due pose lunghe. Sette altri confronti con supporto sufficiente non superano l'accordo tra le pose brevi.

In queste condizioni il limite interessa anche il DQ delle pose lunghe. Il risultato è diagnostico e non autorizza la rimozione dei flag in produzione. Per verificare il recupero serve ricalcolare le maschere separatamente su esposizioni di durata simile e controllare il rifiuto degli artefatti. I FITS originali e tutti gli altri bit sono rimasti integri. Non sono registrate chiusure scientifiche.
