# BKL-046 — verifica storica del trasferimento su GitHub

La verifica cerca copie byte per byte dei 708 rapporti storici incorporati nella conoscenza v1.146. Il confronto usa lo ZIP di conservazione con SHA-256 già fissato. Ogni rapporto è riletto e verificato per lunghezza e SHA-256. Durante la lettura si calcola anche l’identificativo Git del blob, indipendente dal nome del file.

L’istantanea del repository pubblico comprende 599 rami, cinque tag e gli head delle PR #586 e #659. La copia Git non è shallow. Un secondo inventario dal remoto conferma i 604 riferimenti ordinari. Due attraversamenti degli alberi concordano sui 19.638 identificativi dei blob raggiungibili. Il confronto considera 925.181.579 byte di rapporti e restituisce **zero corrispondenze esatte**. Due esecuzioni hanno prodotto lo stesso riscontro.

Il controllo copre la cronologia raggiungibile dai riferimenti fotografati e i rapporti come singoli blob Git. Copie riformattate, rapporti incorporati in altri contenitori, asset delle release e riferimenti diversi da quelli rilevati richiedono verifiche distinte. I byte storici e gli inventari completi sono custoditi sullo storage fisico. Il trasferimento completo e il perimetro di ridistribuzione restano aperti.

SHA-256 di `riscontro.json` `547ba055d0a1a4aa12734f95ccb513afb3c0cc76449d2d5ff08e642f3b298ff0`.
