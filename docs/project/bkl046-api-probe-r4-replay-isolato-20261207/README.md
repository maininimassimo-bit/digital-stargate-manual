# BKL-046 · Ripristino del collaudo di rilascio R4

I due commit precedenti forniscono quattro oggetti. Altri undici ingressi con impronta fissata, fra cui il modulo candidato, i due descrittori e i file statici di fiducia del coordinatore, sono stati recuperati dalla VM. Il manifesto identifica la provenienza e la SHA-256 per ciascun oggetto.

Il ripristino in una directory nuova da ZIP archiviato sul K fisico ha avviato due processi Node indipendenti. Entrambi hanno prodotto byte per byte il riscontro pubblicato, con nove casi di riferimento e sei casi di rilascio. Il banco ha letto i dati dall'archivio verificato. L'accesso a un percorso assente dal manifesto viene respinto dal banco. Il registro del coordinatore era simulato.

Per riprodurre usare `node riproduci.cjs <directory-archivio-estratto>` con l'eseguibile dalla SHA-256 indicata. I blob operativi risiedono negli archivi H e K. GitHub ospita il manifesto, il riproduttore e il rapporto.