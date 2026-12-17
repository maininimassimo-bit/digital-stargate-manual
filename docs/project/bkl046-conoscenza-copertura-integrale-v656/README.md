# BKL-046 — Audit della consegna dei rapporti v1.146

L'audit v656 verifica il contenuto della capsula storica di 708 rapporti e lo confronta con l'albero Git completo del commit 6cbc26eb82bf4352153ce8cf3a1c545b6f04c114 della PR #659. Ogni oggetto locale è stato verificato individualmente per dimensione e SHA-256. I byte originali sono stati usati per calcolare il Git blob, quindi i confronti includono anche i file pubblicati con nomi o percorsi diversi.

| Esito | Rapporti |
| --- | ---: |
| Originali verificati nella capsula | 708 |
| Originali esatti presenti nel commit | 175 |
| Originali esatti da consegnare | 533 |
| Tra gli assenti, percorsi portabili segnalati dall'inventario ancora presenti nell'albero | 6 |
| Tra gli assenti, con indicatori di revisione nell'inventario | 230 |

I 303 rapporti senza indicatori nell'inventario richiedono comunque una revisione del contenuto prima della pubblicazione. Il riscontro riporta i conteggi della copertura e degli indicatori, che possono sovrapporsi. Il dettaglio per ordinale è conservato sullo storage di progetto.

Il verificatore richiede nell'ordine il percorso della capsula, l'inventario v590, il JSON dell'albero Git ricorsivo ottenuto dall'identità dell'albero del commit, la destinazione locale del rapporto e l'identità del commit. L'audit misura la consegna degli originali v1.146. Le prove e i criteri scientifici hanno il proprio registro.