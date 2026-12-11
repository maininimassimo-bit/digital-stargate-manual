# BKL-046 · Associazione dei controlli Drizzle ai percorsi su DSG-Shared

La preparazione ha verificato i quattro XISF di v167 e ha scritto gli otto descrittori XDRZ con riferimenti assoluti al volume O. Gli otto pacchetti di parametri rimandano a quei descrittori. Il controllo XML verifica che geometria, pesi e offset rimangano identici ai modelli archivio. La rilettura ha controllato i digest dell'intero insieme e dei tre file PixInsight, ImageIntegration e XISF installati.

La funzione di costruzione dei parametri è stata collaudata sugli otto pacchetti in Node con un oggetto simulato. Conserva una rilettura per ogni proprietà e per le due enumerazioni. Il collaudo respinge una build diversa, un percorso relativo, un valore enum diverso, una proprietà mancante e un setter che restituisce il valore errato. Il costruttore non chiama executeGlobal.

La rilettura dei parametri nella build 1719, la catena di custodia per una nuova esecuzione e l'adattatore delle uscite richiedono ancora un piano eseguibile specifico con revisione e ammissione. Questa fase materializza e verifica i dati di ingresso. PixInsight è rimasto chiuso e il coordinatore non è stato modificato.
