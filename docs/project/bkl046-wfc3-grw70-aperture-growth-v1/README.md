# BKL-046 · Crescita dell’apertura fra 5 e 10 pixel su GRW+70°5824

L’analisi usa le somme fotometriche congelate di 24 pose WFC3. Misura la frazione di flusso nell’anello 5–10 pixel e il suo contributo alla differenza di colore fra visite dello stesso chip. Il calcolo usa 2.500 log10(F10/F5) per filtro e verifica che il contrasto fra visite coincida con la differenza fra i risultati ai due raggi. Per i FLC, la propagazione usa la covarianza fra aperture annidate già calcolata nel precedente modello di rumore. Per i FLT riporta solo le stime puntuali.

L’anello contiene dal 4,76% al 7,59% del flusso FLC misurato entro 10 pixel. Su 48 confronti di colore fra visite, il contributo assoluto mediano è 6,45 mmag e il massimo 20,79 mmag. Nel caso UVIS2 F438W−F814W fra le visite ibbsb0 e ibbsd5, lo scarto assoluto passa da 22,63 mmag a 5 pixel a 1,84 mmag a 10 pixel. Sullo stesso insieme, FLT e FLC differiscono al massimo di 0,341 mmag nella stima del contributo dell’anello.

La soglia di tre volte l’incertezza propagata viene superata da 22 confronti con ERR, 20 con ERR più MAD e 13 con ERR più fondo per settori. I confronti condividono visite e filtri. I conteggi descrivono la sensibilità al modello di rumore del campione. L’effetto empirico dell’anello può includere centratura, fondo e risposta del rivelatore. L’asse FILTER_COLOR/2 resta aperto.

L’archivio conserva i due rapporti di ingresso già verificati. Dopo averlo estratto, passare la directory estratta come primo e secondo argomento di analizza.py e un nuovo percorso JSON come terzo argomento. Gli input si trovano nelle rispettive sottocartelle. Il replay deve coincidere byte per byte con riscontro.json. [Protocollo](protocollo.json) · [Riscontro](riscontro.json)

