# M42 · Sensibilità fotometrica a due gruppi di flat

Il confronto rilegge gli originali e usa le stesse 44 stelle, le stesse coordinate Gaia sul rivelatore e la stessa divisione fra 20 stelle di normalizzazione e 24 di verifica del test precedente. La misura con il solo dark, al raggio di 7 pixel, coincide esattamente con il risultato archiviato. Cinque flat di 2,5 s a ISO100 sono stati separati in due gruppi disgiunti da tre e due pose, alternando gli indici temporali. Il livello del nero nei metadati viene sottratto separatamente per fase prima della normalizzazione.

| Misura sulle 24 stelle di verifica | Solo dark | Flat A | Flat B |
| --- | ---: | ---: | ---: |
| 95° percentile dello scarto fotometrico relativo | 14,03% | 14,10% | 14,02% |
| 95° percentile del cambiamento assoluto rispetto al solo dark | 0,00 pp | 0,64 pp | 0,62 pp |
| 95° percentile dello scarto del rapporto tra i verdi | 10,73% | 10,61% | 10,69% |

I due gruppi differiscono dello 0,29% al 95° percentile sulla risposta locale per fase, nelle aperture lungo i percorsi effettivi. La variazione temporale di tale risposta rispetto alla mediana della traiettoria vale 0,32–0,33% al 95° percentile. La replica con esclusione rigorosa dei pixel non positivi o saturi nei cinque flat ha restituito output identici byte per byte.

La correzione con i flat disponibili lascia quasi invariata la dispersione su questo campione. Il risultato riguarda i percorsi e le stelle misurate. Rimangono da verificare dark-flat compatibili, linearità, continuità del treno ottico, fonti degli scarti residui e prova nativa con PixInsight.

Il dettaglio resta su H con SHA‑256 98899276a90ba0e90ce4d0dc339facdd4ca9fa9d77ed709013522992de449b669.

[Protocollo](protocollo-flat-gaia.json) · [Riscontro](riscontro-flat-gaia-supporto.json) · [Verificatore](verifica-flat-gaia-supporto.py) · [Fotometria di riferimento](fotometria-relativa-gaia.md)