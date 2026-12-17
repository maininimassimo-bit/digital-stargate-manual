# BKL-046 · Ripristino offline della base v1.146 e dei 708 rapporti

La capsula locale riunisce due archivi già custoditi su H. Il primo contiene il JSON integrale v1.146, i 20 oggetti del publisher v571 e le sei dipendenze riutilizzate. Il secondo contiene i 708 originali storici. La capsula unificata contiene anche entrambi i verificatori fissati per impronta.

La rilettura ha ripristinato i due archivi in una directory temporanea nuova. I verificatori hanno letto i 1.153.824.341 byte della base e i 925.181.579 byte dei rapporti, senza accesso ai checkout e senza ricorrere a GitHub. Due esecuzioni hanno dato riscontri identici. La capsula da 61.539.019 byte è custodita su H. Per riprodurre usare Python 3.12 con ripristino.py, modalità verify, percorso della capsula e un nuovo percorso di uscita.

La verifica GitHub mirata ha cercato il blob esatto della capsula v571 e asset di release della stessa dimensione nei due repository già esaminati. Il blob ha restituito HTTP 404 in entrambi e non è emerso un asset di quella dimensione. Il controllo riguarda quei canali e quella capsula. La base integrale resta da rileggere dalla destinazione approvata. Per i rapporti storici esiste un riscontro distinto, con 675 originali su GitHub e 33 custoditi localmente. [Ricostruzione dei rapporti storici](../bkl046-consegna-675-ricostruzione-20261203/README.md)

La nuova capsula integrale resta su H. Su GitHub sono pubblicati il verificatore, la ricevuta e il riscontro dei canali. Il publisher non è stato rieseguito. Nessuna chiusura scientifica.