# BKL-046 · separazione di offset e guadagno sui dome flat DECam S12

Sei dome flat r da 12 s, provenienti da tre notti, coprono un intervallo
di circa il 5,93% del livello medio per amplificatore. Anche mettendo
insieme tutte le pose, il numero di condizionamento è 97,07–97,27.
Per le coppie della stessa notte sale a 173–2.199. Con un errore
opportunamente orientato e limitato a 1 ADU per posa, la stima
dell'offset può spostarsi di circa 40 ADU con tutte le pose e
di 87–1.099 ADU usando una sola coppia. Questo è un limite
deterministico del modello, senza una stima della sua probabilità.

Su 10.752 blocchi centrali comuni per amplificatore, si stima la
mappa con due notti e si valuta la terza sui medesimi blocchi. Il
modello moltiplicativo da solo ottiene un P95 dello 0,093–0,098%.
Il modello con entrambi i termini ottiene lo 0,096–0,291% e peggiora
la previsione in 10 dei 12 confronti posa-amplificatore. Il termine
additivo cambia da 139 a 477 ADU RMS tra fit che escludono notti
differenti. Il livello centrale osservato della posa esclusa è
fornito a tutti i modelli.

Il controllo quantifica quanto poco questi livelli vincolino una
separazione stabile di offset e guadagno. La metrica riguarda il
trasferimento della struttura relativa in cupola. Una qualifica
causale richiede acquisizioni a livelli più distanti nello stesso
assetto, con bias e stabilità del campo controllati. I due ricalcoli
dagli stessi FITS su H: e sul K: fisico hanno prodotto lo stesso
rapporto. Il registro e la conoscenza v451 conservano aperto
DIFFUSE_BACKGROUND/2 e tutti gli altri assi.

Per riprodurre, passare a `misura.py` la cartella v521 con i sei
FITS e i relativi script, protocollo e riscontri, più un nuovo
percorso di uscita JSON. Il programma usa il runtime congelato dal
controllo v521 e riproduce quel rapporto prima di proseguire.
