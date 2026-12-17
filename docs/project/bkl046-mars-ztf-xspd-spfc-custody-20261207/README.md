# BKL-046 MARS/ZTF — custodia delle esportazioni SPFC

L'adattatore padre usa la custodia NTFS del tentativo per rileggere, nell'ordine, le quattro esportazioni del profilo XSPD prima e dopo SPFC in Orion e M20. Vincola ogni esportazione all'identità della sessione e del tentativo, all'invocazione, al campo e alla fase. Dopo il confronto con la ricevuta iniziale restituisce l'impronta semantica e il pin NTFS. Le quattro identità dei file devono essere distinte. La custodia preesistente mantiene gli handle fino all'uscita provata del processo originale.

La replica su DSG-Shared ha respinto una riapertura in scrittura per tutti e quattro i file del caso nominale. Ha respinto una sessione diversa, un'alterazione della QE, la perdita di ammissione simulata e il replay dell'ultima lettura. Due esecuzioni hanno prodotto lo stesso riscontro.

Le esportazioni del profilo sono simulate. Il test usa il catalogo di fabbrica e il frammento ZTF effettivi, file NTFS e un processo testimone. Nel launcher esatto il padre deve fornire le identità delle esportazioni prodotte da FilterManager, il profilo iniziale custodito e la verifica live R4. Nessuna ammissione canonica o esecuzione PixInsight.
