# Dither WCS nelle due visite ACS/WFC di NGC 288

La verifica è stata ripetuta su cinque FLT MAST della seconda visita `j9l9ad010` seguendo l’ordine dell’associazione ASN archiviata. Sono state utilizzate la stessa griglia con passo di 128 pixel, le distorsioni WCS dei prodotti integrali e la stessa soglia toroidale di 0,1 pixel della prima visita. Il controllo a puntamento ripetuto ha dato frazione zero per tutti i confronti.

| Visita | Confronti esposizione–chip | Sempre sotto 0,1 pixel | Sempre almeno 0,1 pixel |
|---|---:|---:|---:|
| `j9l9ab010` | 20 | 2 | 0 |
| `j9l9ad010` | 20 | 2 | 0 |

Nella seconda visita entrambi i confronti sempre sotto soglia riguardano la coppia `j9l9ada9q` e `j9l9adabq`. La distanza di fase mediana è 0,0621 pixel sul chip 1 e 0,0308 sul chip 2, su 561 punti comuni per chip.

Il risultato riproduce il riscontro geometrico su una seconda visita dello stesso campo. Restano da misurare gli effetti del dither sul ricampionamento, sulla PSF e sulla fotometria. I due confronti per coppia appartengono alla stessa visita e sono distinti per chip. [Riscontro con misure per coppia](NGC288-dither-WCS-seconda-visita.json).

## Confronti per durata

In entrambe le visite, tutti i casi sempre sotto soglia accoppiano una posa da 10 s con una da 130 s.
Per le sole pose da 130 s, la tabella indica l'intervallo tra i 12 confronti esposizione–chip di ciascuna visita.

| Visita | Punti comuni con distanza di fase di almeno 0,1 pixel |
|---|---:|
| `j9l9ab010` | 94,6–97,8% |
| `j9l9ad010` | 95,3–98,1% |

[Misure ripartite per durata](NGC288-dither-WCS-per-durata.json).
