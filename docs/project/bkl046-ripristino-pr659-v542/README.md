# Ripristino parziale da un commit della PR #659

Una nuova directory ha ricevuto 29 file dal commit df1da6b82515033f89e912985f56c2470a8d0b3c. L'inventario registra percorso, identificativo Git, lunghezza e SHA-256. Sono stati verificati i byte effettivamente scaricati.

Il protocollo DECam v519 è stato ricostruito con il verificatore, il protocollo, la selezione v518 e le tre dipendenze testuali v510 recuperate da GitHub. La ricevuta di acquisizione e 12 estratti FITS sono stati aggiunti separatamente dallo storage di progetto e verificati per SHA-256. Il calcolo usa Astropy e NumPy dal runtime della VM. Due esecuzioni dalla nuova directory riproducono esattamente il JSON remoto di v519.

Questo collaudo dimostra il recupero del perimetro pubblicato e la riproducibilità con le dipendenze locali dichiarate. Restano aperti il recupero dei FITS e del runtime dalla sola destinazione GitHub, la consegna della baseline finale e la ridistribuzione dello storico integrale. I criteri finali del trasferimento restano aperti.
