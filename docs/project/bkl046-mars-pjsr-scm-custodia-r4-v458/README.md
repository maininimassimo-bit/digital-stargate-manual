# BKL-046 — Custodia del registro R4 durante la transizione MARS

Il componente fornisce all'orchestratore v432 una verifica ripetibile della prenotazione trattenuta. Apre il file host.lock esistente con accesso in lettura e condivisione disabilitata. Tiene aperti i tre record originali con condivisione della sola lettura. Controlla l'identità NTFS attraverso gli handle Win32, rilegge gli hash e richiede che la ricevuta di rilascio resti assente. Gli handle restano aperti durante il controllo del chiamante. Il verificatore scaduto viene respinto prima di consultare gli handle.

Su DSG-Shared, un secondo processo ha ricevuto Win32 32 sia per il lock concorrente sia per l'apertura in scrittura di active.json nella replica. Dopo la chiusura, entrambe le aperture sono riuscite. Sono stati respinti un lock sostituito, un originale alterato, una ricevuta di rilascio comparsa durante la verifica e un richiamo dopo la fine del contesto. Le repliche sono identiche.

Il registro canonico è stato riletto prima e dopo il collaudo con controllo delle impronte, senza acquisirne il lock. Il componente deve essere collegato al chiamante amministrativo protetto, dopo il suo lock e prima delle modifiche SCM. Restano da verificare la custodia completa nella directory amministrativa, l'osservazione live della sonda e la transizione reale del servizio. Nessuna riconciliazione o ammissione PixInsight è stata eseguita.

