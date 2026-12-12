# BKL-046 · Riscontro dei prerequisiti esterni dei due soggetti MARS v13

La rilettura usa lo ZIP v13 fissato nel fascicolo di revisione. Ricostruisce il legame dei due soggetti con manifest launcher, configurazioni e manifest runtime. Coincidono dimensione e SHA-256 di tutti i 9.450 file Python, 3.824 file delle dipendenze FITS e otto file installati indicati dai due launcher. La directory di lavoro su O: ha la stessa identità indicata in entrambi i soggetti.

Fra i file Python, 580 hanno più collegamenti fisici. Il controllo ACL separato esegue la funzione originale estratta dal candidato con i 580 file e 172 directory antenate. La funzione ha restituito l'esito previsto dal launcher. Il riscontro Python e quello ACL sono separati per rendere riproducibili i due livelli di verifica.

I record R4 della prenotazione v12 sono risultati invariati nella rilettura. Il controllo riguarda i prerequisiti esterni del programma e la custodia del runtime. Restano da verificare la pubblicazione protetta del controllo firmato, le revisioni e l'ammissione. Zero esecuzioni native.

Per riprodurre, eseguire verifica.py con Python isolato, lo ZIP v13 e un nuovo percorso JSON. Eseguire verifica-acl.cjs con lo stesso Node del launcher e passare il percorso del Python fissato e dello ZIP. I controlli leggono il materiale originale senza estrarlo.
