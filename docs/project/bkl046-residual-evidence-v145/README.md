# BKL-046 · Stima del termine di trasporto residuo tra epoche nel campo LMC

Ho riprodotto le decisioni, i centri e i quattro controlli v144. Su ciascuna delle 11 celle valutabili ho stimato simultaneamente un affine bidimensionale e un solo coefficiente per il vettore di trasporto Gaia di ciascuna stella. La stima usa soltanto le ancore e la stessa penalità radiale Huber. I controlli con coefficiente zero e uno restano identici a v144. Il confronto usa le stesse 444 occorrenze di verifica per tutti i rami.

| Modello | P90 minimo–massimo sulle 11 celle |
|---|---:|
| Coefficiente fisso 0 | 0,182–0,229 px |
| Coefficiente libero | 0,148–0,211 px |
| Coefficiente fisso 1 | 0,750–1,742 px |

Il coefficiente libero va da 0,069 a 0,146 e riduce il P90 in tutte le 11 celle rispetto al controllo statico. Otto occorrenze superano comunque 0,25 px. Il fit descrive il termine differenziale che resta nei dati distribuiti. Non converte il coefficiente in un'epoca di riferimento e non modifica le decisioni del protocollo.

Il codice pubblico DrizzlePac documenta un parametro di epoca che può richiedere posizioni del catalogo all'epoca di osservazione, all'epoca nativa del catalogo o a un'epoca specificata. Gli headerlet attivi verificati identificano Gaia eDR3, senza indicare nel record ispezionato il valore usato per quel parametro. Occorre una ricevuta del catalogo effettivamente usato o una verifica indipendente delle coordinate. [Codice STScI DrizzlePac](https://drizzlepac.readthedocs.io/en/latest/_modules/drizzlepac/haputils/astrometric_utils.html)

Replay identico, zero ammissioni modificate, zero prove PixInsight e zero chiusure scientifiche.
