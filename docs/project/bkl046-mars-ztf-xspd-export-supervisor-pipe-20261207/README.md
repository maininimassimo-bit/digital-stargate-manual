# BKL-046 MARS/ZTF — pipe tra l'esportatore XSPD e il supervisore

L'esportatore PJSR e l'adattatore Python usano una pipe di processo reale su DSG-Shared. Il client invia percorso, lunghezza e SHA-256 per ciascuna fase. Il padre rilegge gli XSPD con la custodia NTFS del tentativo e restituisce il pin e l'attestazione semantica. Il client verifica i quattro pin. Il padre rifiuta l'uscita anticipata dalla custodia e libera gli handle dopo l'uscita del Node originale.

Nel caso nominale sono verificate tutte e quattro le esportazioni. Il quarto file è rifiutato quando cambiano la QE o i byte tra l'esportazione e la presa in custodia. In entrambi i casi i primi tre file restano in custodia fino all'uscita. Due esecuzioni hanno prodotto gli stessi byte di rapporto.

La replica usa FilterManager simulato e gli stessi verificatori e adattatori candidati. La pipe del banco usa lo standard input e output del processo testimone. Restano da qualificare il trasporto effettivo tra PixInsight e il padre e l'esecuzione di FilterManager nel profilo isolato ammesso da R4. Nessuna ammissione canonica o esecuzione PixInsight.
