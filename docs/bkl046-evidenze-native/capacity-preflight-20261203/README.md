# BKL-046 · Riscontro della capacità su DSG-Shared

Tre letture di memoria su DSG-Shared hanno rilevato almeno 10,67 GiB di RAM disponibile e 15,03 GiB di margine di commit. I valori osservati superano le soglie di 8 e 12 GiB. La prova nativa deve verificare di nuovo le disponibilità al momento dell’ammissione.

Il volume O ha una capacità di circa 320 GiB e 230.916.096 byte disponibili, pari a circa 220 MiB. Dopo la sua partizione risultano 16.896 byte del disco virtuale. C ha circa 97 GiB disponibili e U circa 3.609 GiB. Il parent MARS v343 vincola il percorso di lavoro a O.

Per un confronto concreto sono stati riletti i sette file della fixture MARS del gradiente. Sei nuove uscite FITS con la stessa geometria e formato dei sei ingressi occuperebbero 201.398.400 byte. Resterebbero solo 29.517.696 byte su O, circa 28 MiB, prima di file temporanei, modelli e altre evidenze. Questa è una stima condizionale per quella fixture. Lo spazio sufficiente per un intero tentativo scientifico non è verificato e lo spazio degli altri volumi non è stato sommato a O. Nessuna prova né ammissione è stata richiesta.
