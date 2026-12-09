# Diagnostica della copertura ACS di Orione

Riprodurre dai FITS con le impronte del controllo pubblicato la geometria, il campionamento bilineare e la maschera senza sfocatura. Per ogni bit DQ contare i campioni geometricamente idonei che intercettano il bit, anche combinato con altri, e misurare la copertura se si ignorasse quel solo bit. Le simulazioni non includono misure di flusso e non autorizzano l'uso dei pixel marcati.

Misurare anche la copertura ottenibile escludendo ancora tutti i pixel marcati, ma permettendo a ciascun campione di provenire da una delle due esposizioni della stessa banda e visita. Un eventuale seguito fotometrico richiede un protocollo distinto per pesi, durata e composizione. Mantenere in tutti i casi la soglia dell'80%.
