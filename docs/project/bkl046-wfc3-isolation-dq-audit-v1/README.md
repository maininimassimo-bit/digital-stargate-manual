# BKL-046 · Flag DQ e veto di isolamento WFC3

L'audit ricalcola le misure sui nove FITS del Quintetto di Stephan e sui sei FITS di 47 Tucanae e Omega Centauri già archiviati. Il ramo di controllo confronta per intero i campi, i dati per chip, i contatori e le misure con i rapporti congelati. Il ramo diagnostico ignora come causa di veto solo massimi con codice DQ 4096, 8192 o la combinazione dei due. Codici misti con altri bit, soglie, aperture, centri, fondo ed esclusioni fotometriche sono mantenuti. Il conteggio di tutti i massimi con DQ non nullo è una classificazione descrittiva. [Definizione dei bit UVIS in STScI](https://hst-docs.stsci.edu/wfc3dhb/chapter-2-wfc3-data-structure/2-2-wfc3-file-structure)

| Campo | Veti F606W | Veti con soli massimi a DQ non nullo | Veti rimossi dal ramo raggi cosmici |
|---|---:|---:|---:|
| Quintetto di Stephan, tre puntamenti | 55.445 | 69 | 0 |
| 47 Tucanae | 22.968 | 18 | 0 |
| Omega Centauri | 67.013 | 0 | 0 |
| Totale | 145.426 | 87 | 0 |

Nelle tre bande, nessun veto era sostenuto esclusivamente da massimi con i soli bit di raggio cosmico. Nessuna sorgente è diventata ammissibile nelle tre bande. In F606W, il limite superiore ottenuto contando tutti i casi sostenuti esclusivamente da massimi con DQ non nullo è circa lo 0,060% dei veti. Sottrarre tutti questi casi sarebbe un controfattuale descrittivo e includerebbe anche condizioni diverse dai raggi cosmici.

La presenza di un massimo con DQ zero non stabilisce che sia una sorgente celeste. Rimane da discriminare tra vicini ripetibili nel cielo e massimi transitori senza flag, usando pose ripetute o un catalogo esterno. Questi rapporti conservano zero chiusure scientifiche e zero esecuzioni native.

Per ripetere, verificare le due impronte in `input-archivi.json`, estrarre ciascun pacchetto d'ingresso e passare al rispettivo programma di diagnosi la directory estratta, le dipendenze Astropy/NumPy, un nuovo percorso di rapporto, lo SHA-256 della ricevuta di acquisizione, il protocollo di questo audit e la modalità `strict` o `pure_cosmic`. I confronti con i rapporti congelati e la riconciliazione sono in `riconcilia.py`. I due rapporti di riconciliazione coincidono byte per byte.

