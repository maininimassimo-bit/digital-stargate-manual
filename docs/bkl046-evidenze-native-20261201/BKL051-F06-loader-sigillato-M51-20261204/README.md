# BKL-051 F06 M51 · Loader sigillato e termine del passaggio FD4

La revisione ARB ha riprodotto due difetti tecnici sul soggetto precedente. Il percorso di ingresso rifiutava l’import usato dal gate della console. Il passaggio di autorità sul descrittore originale FD4 poteva restare pendente oltre termine senza arrivare al trasporto già limitato.

Il loader e i due wrapper d’ingresso espongono solo types.isProxy per questa dipendenza. Il resto dei moduli mantiene le regole di importazione precedenti. Il passaggio FD4 è monouso. Allo scadere dei 15 secondi monotoni, all’uscita del padre, alla chiusura del canale o a un errore, la chiamata fallisce e chiude il proprio canale senza segnalare il processo. Il callback di scrittura tardivo non può cambiare l’esito.

Sul pacchetto aggiornato il percorso esterno reale ha superato sei prove di ingresso. Il segnaposto viene respinto dal verificatore di autorità prima di qualsiasi avvio. Il collaudo ha anche verificato sei eventi del canale FD4 con clock e pipe di prova. Due ripetizioni hanno prodotto gli stessi rapporti. Le impronte dei due wrapper esterni sono nel rapporto di ingresso. Il pacchetto ricongelato e verificato resta sul K fisico.

La revisione è tecnica, con autorità non valida di laboratorio. Il trust attestato di produzione, le revisioni sul soggetto operativo definitivo e l’ammissione R4 restano necessari per la prova PixInsight.