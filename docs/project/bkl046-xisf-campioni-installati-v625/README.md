# BKL-046 — Lettura XISF su campioni distribuiti con PixInsight v625

Tre XISF distribuiti con l'installazione sono stati letti senza eseguire PixInsight. I metadati dei file riportano PixInsight 1.9.3 come creatore. Due immagini RGB UInt8 usano un blocco incorporato in XML, mentre una immagine monocromatica UInt16 usa un blocco allegato con rimescolamento dei byte.

Il decoder usato in v606 e un secondo lettore del contenitore hanno prodotto le stesse impronte su 287.093.408 byte di campioni. Entrambi usano la stessa libreria Zstandard. Il confronto verifica geometria, estrazione e ordine dei byte sui tre file. Gli asset dell'installazione restano sul posto. Il pacchetto SPCC storico esatto non è stato ritrovato nelle fonti controllate e questa verifica non riguarda gli XISF Float32 o Float64 della futura prova nativa BackgroundNeutralization.
