# BKL‑051 F06 · Controllo dell'ordine dei pixel M51

Un controllo negativo scambia due tratti di riga all'interno della stessa regione in ciascuno dei due flat. Lo scambio conserva l'appartenenza dei pixel alle regioni e la corrispondenza sinistra–destra. Il comparatore F06 congelato accetta tutti gli 800 valori statistici delle cinque coppie permutate, oltre a quelli originali.

Python e JavaScript ricostruiscono indipendentemente le impronte SHA‑256 dei due vettori `UInt16LE` e della loro differenza `Int32LE`, tutti in ordine riga per riga. Le implementazioni concordano sui dati originali e permutati. Lo scambio modifica tutte e 15 le impronte, pur lasciando invariato l'esito del comparatore statistico.

Il riscontro fornisce un riferimento per verificare l'ordine dei pixel nel futuro confronto con il lettore nativo. Il piano congelato rimane com'è. La rilettura nativa, l'ammissione R4 e l'accettazione scientifica restano aperte. Nessuna prova PixInsight è stata eseguita.
