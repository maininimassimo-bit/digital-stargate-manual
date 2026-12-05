# BKL-046 — Pacchetto di revisione per la custodia SCM v417

Lo ZIP su H: contiene 802 file con elenco esatto e SHA-256 per ciascuno, più il manifest. Sono inclusi i 792 file del runtime fissato e i sorgenti del carico di inizializzazione. Il file SCM vincola il carico e la policy. La policy fissa il SID atteso, l'identità NTFS della directory R4 e l'impronta della prenotazione trattenuta.

Lo ZIP viene verificato senza estrazione. Il controllo esclude materiale di firma. Il solo file con estensione PEM è il certificato pubblico di esclusione CA già fissato nel runtime, verificato per impronta e delimitatori. La verifica dell'impronta finale rilegge l'archivio nella destinazione risolta della mappatura U: e verifica il nome e la directory. Le due verifiche hanno prodotto lo stesso riscontro.

Il manifest ha uno schema di revisione distinto da quello della sonda approvata v375. Il pacchetto non contiene un installatore o una chiave di produzione. La sonda e il suo riscontro con token reale restano il primo passo sul desktop della VM. Il carico candidato richiede una revisione distinta della messa in servizio e della DACL. Il registro R4 è stato letto e verificato, senza modifica. Nessuna installazione, ammissione o esecuzione PixInsight.
