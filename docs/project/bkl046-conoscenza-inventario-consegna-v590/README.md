# BKL-046 · Verifica della consegna storica v1.146 v590

Il controllo rilegge l'originale completo del file di conoscenza v1.146 dall'archivio della pubblicazione storica v571. L'originale misura 1.153.824.341 byte e ha SHA-256 `7b11789d0616b54cb002c506f0bd2c4e4cfb123a0569f8c409a09da67b2e567e`. La verifica rilegge anche tutti i 708 rapporti storici dall'archivio dedicato. Il confronto usa dimensioni e identificativi Git calcolati sui byte originali.

Nell'albero della PR #659 fissato dal commit `80a7ebf6487017272da903ef88af860878cdcc02` risultano 31 rapporti originali e 6 copie portabili. Altri 671 rapporti non hanno una corrispondenza verificata in quell'albero. Restano quindi 677 originali da verificare su GitHub, comprese le sei voci con copia portabile. L'originale integrale non ha una corrispondenza byte per byte nell'albero esaminato.

Fra i 677 originali residui, il controllo automatico trova riferimenti a percorsi assoluti in 203 rapporti, URL in 45 e nomi di file FITS o NumPy in 23. Le categorie possono sovrapporsi. I segnali servono a indirizzare la revisione del materiale. L'esito non qualifica i diritti di ridistribuzione e non prova l'assenza di riferimenti in altri alberi, archivi o formati.

Due esecuzioni hanno prodotto lo stesso riscontro. Il dossier su H: fisico conserva l'inventario dettagliato e gli input. Su GitHub sono pubblicati il verificatore e il riscontro aggregato. Il publisher storico è stato solo verificato in lettura.
