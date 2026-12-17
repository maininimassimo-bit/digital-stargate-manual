# Registrazione della posa A8 da un secondo

Per ciascuna scia proiettare su A8 le stelle del catalogo appaiato v757 dal FITS da 10 secondi della visita corrispondente. Cercare controlli entro 500 pixel A8 dalla media geometrica dei pixel saturi coincidenti, escludendo i 20 pixel centrali. Richiedere DQ zero in un nucleo da 5×5, un massimo unico nel raggio di ricerca di 5 pixel e un eccesso al picco maggiore di 8 ERR. Calcolare il baricentro positivo nel nucleo dopo la sottrazione della mediana locale. Scartare celle ripetute entro cinque pixel su A8 in ordine di indice di catalogo.

Assegnare al controllo gli indici di catalogo divisibili per tre prima del fit. Stimare una traslazione mediana dagli altri. Richiedere almeno 20 stelle di stima, 10 di controllo e un P90 dei residui dei controlli non superiore a 0,75 pixel. Il taglio per stabilizzare il fit è un pixel dalla mediana iniziale e si applica al solo gruppo di stima. Conservare il risultato non qualificato se la soglia non è raggiunta.

Per i gruppi qualificati applicare la traslazione e rileggere il DQ al centro e nelle finestre 7×7. Misurare la distanza fra i centri registrati di 1079 e 1152, sui quali il WCS iniziale indica una possibile sovrapposizione. La registrazione e la coincidenza delle regioni sono evidenze geometriche. L'identificazione stellare e la fotometria rimangono verifiche distinte.
