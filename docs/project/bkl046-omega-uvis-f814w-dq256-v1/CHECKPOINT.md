# BKL-046 · Confronto DQ256 in Omega Centauri

Il replay in un guest Linux isolato usa le due pose UVIS F814W da 697 s di GO-15594. Le due configurazioni differiscono solo per driz_sep_bits, rispettivamente 0 e 256. Le pose brevi da 40 s e 50 s restano sui DQ d'archivio. I criteri fotometrici e la registrazione Gaia FPR sono quelli già riprodotti.

Sono state selezionate 256 posizioni per ciascuno dei quattro chip-esposizione senza consultare le maschere. Si conserva il criterio di contrasto con la posa gemella, usando in Omega Centauri l'unione dei cataloghi Gaia DR3 e FPR per escludere le vicinanze di sorgenti note.

La geometria relativa d'archivio è un limite esplicito del replay. Nei quattro confronti per direzione e chip, il cambiamento relativo rispetto alle trasformazioni Gaia FPR ha P90 tra 2,59 e 3,16 pixel nativi. Il valore è un confronto fra trasformazioni campionate sul campo comune, con riferimento alle soluzioni astrometriche già verificate. Il guest conserva comunque le WCS originali identiche nelle due configurazioni. Una nuova prova con WCS relative qualificate resta necessaria per separare gli effetti di registrazione da quelli della maschera.

Nel primo avvio il filtro delle pose confrontava il ruolo scientifico long con il nome della configurazione control, ottenendo zero input. L'assert ha fermato il replay prima della generazione delle maschere. La ripetizione corregge quel filtro e mantiene identici gli input e il protocollo. I log del primo avvio sono conservati.

Questo checkpoint documenta preparazione, controlli congelati e geometria. La fotometria comparativa e la valutazione dei rigetti sono in attesa dei prodotti di entrambe le configurazioni. PixInsight non è stato eseguito.

