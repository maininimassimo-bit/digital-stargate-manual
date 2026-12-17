# BKL-046 · Comparatore bilineare su ingressi IGAPS

Il comparatore fissa l'impronta del fascicolo da 266 riquadri. Richiede 2.660 piani Float32 little endian, ciascuno composto dai 62×62 pixel interni in ordine di riga. L'inventario delle uscite deve contenere una voce per riquadro, posa e fase, con nome atteso, lunghezza e SHA-256. Verifica il contenuto delle uscite e ricalcola il riferimento dei pixel dagli ingressi fissati.

Misura lo scarto assoluto massimo per immagine e lo scarto relativo di varianza delle differenze sulle aperture 1×1, 3×3 e 7×7, per 3.990 confronti. Le soglie di confronto numerico del pacchetto sono 2e-7 sui pixel normalizzati e 1e-5 sulle varianze relative. Il file dettagliato conserva tutte le fasi con scarto numerico e distingue errori d'integrità dall'esito dei confronti.

Nel collaudo offline, le uscite aritmetiche simulate superano le soglie. I controlli negativi comprendono file mancante, inventario riferito a un altro manifesto, alterazione senza aggiornare l'impronta, voce duplicata, campione non finito con impronta aggiornata e fase errata con impronta aggiornata. Nell'ultimo caso l'integrità formale passa e il comparatore conserva la singola fase come fallimento numerico.

La qualifica riguarda il confronto numerico. La provenienza dal processo originale, le ricevute della prenotazione e la chiusura ordinaria restano responsabilità della catena supervisionata da integrare e revisionare. Nessuna esecuzione nativa in questo collaudo. NOISE_FLUX/3 resta aperto.
