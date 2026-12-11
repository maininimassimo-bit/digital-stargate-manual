# BKL-046 · ZTF Orione · Zero fotometrico su stelle riservate

Controllo su un campo distinto da M20 con 79 stelle comuni, quattro visite e due coppie disgiunte. Le due strategie usano gli stessi flussi fotometrici precedentemente misurati con PSF empirica e gaussiana. Per ciascuna coordinata si usano pieghe 39/40 e 40/39 nelle due strategie. Lo zero scalare è la mediana delle differenze di calibrazione. Il piano affine ha tre coefficienti e si adatta sulle sole stelle di calibrazione.

L'intercalamento riduce le occorrenze riservate sopra la leva massima di calibrazione da 296 a 6 su 316. I miglioramenti della mediana rispetto allo zero scalare passano da 2 a 5 su 8 con PSF empirica e da 0 a 6 su 8 con PSF gaussiana. Gli incrementi mediani con intercalamento sono piccoli, circa 0,00025 e 0,00131 mag. Al 90º percentile migliorano 3/8 e 4/8 confronti, con variazioni mediane dell'errore di +0,00397 e +0,00272 mag.

Il confronto riguarda la ripetibilità tra visite. Le otto combinazioni riusano stelle e immagini, e la partizione cambia insieme la composizione e la geometria dei gruppi. Restano aperti il confronto PixInsight nativo e l'accuratezza assoluta.

Eseguire python -I -S -B confronta.py fonti riscontro-riprodotto.json. L'archivio H/K contiene i due ingressi identificati dalle impronte nel codice: il rapporto fotometrico Orione PSF Stelle Reali e il catalogo PS1 del pacchetto Orione Poisson GLS. Due esecuzioni hanno prodotto byte identici.