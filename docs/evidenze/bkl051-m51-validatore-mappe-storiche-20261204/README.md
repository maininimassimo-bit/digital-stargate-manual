# BKL-051 · M51 · Validatore F06 sulle mappe XISF storiche

Su DSG-Shared il validatore Python della candidata F06 ha riletto le due mappe Float64 archiviate della prova nativa storica. I riferimenti e gli SHA-256 dei dieci flat sono identici e nello stesso ordine nei piani storico e candidato. Il validatore ha operato con dieci handle di lettura sui flat e con copie di prova delle mappe, verificate contro i rispettivi membri dell'archivio.

Ha ricalcolato media e varianza campionaria da 59.443.200 campioni UInt16 e ha confrontato 5.944.320 valori per mappa. L'errore massimo è 2,220446049250313 × 10⁻¹⁶ per la media e 1,7211709488207383 × 10⁻¹⁸ per la varianza. Le impronte complete, le identità dei file durante la lettura e i descrittori di payload e regioni sono risultati coerenti. I rapporti massimi rispetto al limite numerico per pixel sono 0,599% per la media e 0,0326% per la varianza.

Il validatore ha respinto una mappa con impronta errata, un pixel alterato con impronta aggiornata e una verifica dopo il rilascio degli handle sui flat. La mutazione ha interessato una copia di prova, poi ripristinata e verificata contro l'impronta storica.

La prova verifica il lettore e il controllo numerico F06 su XISF reali prodotti dalla versione storica di PixInsight. L'esecuzione nativa della candidata, la sua ammissione R4 e l'accettazione scientifica restano aperte. Il banco ha lasciato vuoto l'output della candidata. Il manifest del dossier su K fissa lo script eseguito, il riscontro integrale e il confronto con il piano storico.
