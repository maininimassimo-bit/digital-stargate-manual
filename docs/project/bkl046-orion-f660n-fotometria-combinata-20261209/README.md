# BKL-046 · Fotometria ACS di Orione su 676 aperture comuni

Il risultato principale combina esposizioni pulite già normalizzate per durata e confronta le visite 06 e 02 sugli stessi campioni di cielo in quattro gruppi banda-visita. Tutte le 676 aperture idonee hanno medie positive in entrambi i filtri e visite.

| Misura con sfocatura di 1″ | Mediana | P05–P95 |
|---|---:|---:|
| F658N, visita 06/02 | 1,003 | 0,996–1,022 |
| F660N, visita 06/02 | 1,023 | 0,421–2,339 |
| Quoziente F660N/F658N fra i due rapporti | 1,016 | 0,422–2,328 |
| Quoziente con pesi di durata / quoziente con pesi uguali | 1,000005 | 0,999944–1,000089 |

Le quattro mediane di esposizione lunga/breve misurate sui campioni puliti in entrambe vanno da 1,00004 a 1,00075, con percentili 5 e 95 complessivamente tra 0,99490 e 1,00655. A seconda del gruppo, il 24,36–29,84% dei campioni nella misura principale proviene da una sola delle due esposizioni. Il confronto senza sfocatura conserva 676 aperture e restituisce un quoziente differenziale mediano di 1,017.

L'ampia dispersione F660N si osserva sulla stessa area di cielo di F658N e persiste cambiando i pesi. Le aperture sono tutte nello stesso quadrante rispetto al centro del reticolo. I percentili descrivono quella regione e non misurano l'incertezza né la riproducibilità fra regioni. Il controllo non attribuisce l'effetto alla passabanda locale. [Verifica della copertura](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/25de45af0bce880239c1446d7e4df23738f52d64)

Il calcolo sui FITS archiviati su H: e la riproduzione sui FITS locali con le stesse impronte hanno generato un rapporto identico. Il verificatore usa il pacchetto del controllo pubblicato e il suo reticolo congelato.
