# Rumore sui pixel nativi delle pose lunghe di NGC 288

Il confronto usa otto coppie MAST FLT/FLC da 130 secondi, quattro per visita, e 32 finestre di 128 × 128 pixel per esposizione, per un totale di 256 finestre. Per ogni coppia usa lo stesso insieme di pixel validi, con DQ zero in entrambe le immagini, ERR positivo e selezione del fondo sul FLT. Il confronto misura le differenze tra pixel a uno e quattro passi lungo ciascun asse del rivelatore, normalizzate per gli ERR dei due pixel.

| Asse | Distanza in pixel | FLT, pose da 130 s | FLC, pose da 130 s | FLT, pose da 10 s | FLC, pose da 10 s |
|---|---:|---:|---:|---:|---:|
| x | 1 | 1,038 | 1,059 | 1,005 | 1,023 |
| x | 4 | 1,090 | 1,103 | 1,022 | 1,041 |
| y | 1 | 1,037 | 1,042 | 1,006 | 1,013 |
| y | 4 | 1,078 | 1,097 | 1,013 | 1,032 |

La tabella riporta la mediana delle dispersioni robuste tra finestre. Il riscontro conserva anche le mediane per esposizione e visita. Le pose brevi sono due e riguardano lo stesso campo. Restano da qualificare la calibrazione del rumore assoluto e il contributo delle correlazioni da ricampionamento.

[Riscontro con misure per esposizione e visita](NGC288-rumore-nativo-pose-lunghe.json).

## Residui del fondo in apertura

Sulle stesse pose si misurano aperture da 2 e 4 pixel, con anello da raggio + 2 a raggio + 5. Ogni misura usa lo stesso supporto per FLT e FLC. Gli ERR sono propagati con pesi unitari nella regione centrale e pesi negativi nell’anello. Il supporto richiede DQ zero, ERR positivi, valori finiti, selezione del fondo sul FLT e copertura minima totale e per quadrante.

| Raggio | Aperture accettate | Aperture respinte | FLT, intervallo tra esposizioni | FLC, intervallo tra esposizioni |
|---|---:|---:|---:|---:|
| 2 px | 6498 | 2718 | 1,076–1,253 | 1,089–1,253 |
| 4 px | 4013 | 5203 | 1,251–1,491 | 1,244–1,466 |

La dispersione misura i residui in aperture selezionate come fondo e include effetti residui del cielo. Il denominatore assume ERR diagonali. Le aperture per i due raggi appartengono agli stessi campi e il confronto lascia aperta la stima della covarianza.

[Riscontro con misure per esposizione e raggio](NGC288-rumore-nativo-aperture-pose-lunghe.json).

## Trasferimento della covarianza tra visite

La correlazione spaziale è stimata separatamente per chip e prodotto sulle finestre valide di una visita. La diagonale è normalizzata a 1. La matrice ottenuta viene applicata ai pesi firmati delle aperture e agli ERR dell’altra visita, conservando lo stesso supporto usato per il confronto diagonale. Le visite condividono il campo e la selezione del fondo è condizionata al FLT.

La dispersione robusta normalizzata si avvicina a 1 in 28 dei 32 gruppi esposizione–prodotto–raggio. L’intervallo dei gruppi passa da 1,076–1,491 con i soli ERR diagonali a 0,703–1,032 con la correlazione trasferita. La deviazione standard prevista aumenta di un fattore mediano tra 1,202 e 1,778 secondo il gruppo. Alcuni gruppi rivelano una sovrastima del rumore. Restano aperte la calibrazione assoluta e la generalizzazione ad altri campi o al rumore dopo ricampionamento. [Misure per gruppo e coefficienti per chip](NGC288-covarianza-aperture-due-visite.json).

## Attenuazione della covarianza

Il fattore moltiplica i termini fuori diagonale della matrice, lasciando la diagonale unitaria. È scelto separatamente su ciascuna visita con una griglia da 0 a 1 a passi di 0,1. Per ogni prova interna la covarianza è stimata escludendo un’esposizione, poi valutata su quella esclusa. Le visite `j9l9ab010` e `j9l9ad010` hanno selezionato rispettivamente 0,5 e 0,6. Ciascun fattore è stato poi applicato alla visita opposta.

| Modello | Scostamento assoluto medio della dispersione robusta dal valore atteso 1 |
|---|---:|
| ERR diagonali | 0,285 |
| Covarianza trasferita completa | 0,117 |
| Covarianza trasferita attenuata | 0,070 |

La distanza da 1 si riduce rispetto alla covarianza completa in 22 dei 32 gruppi esposizione–prodotto–raggio. I risultati riguardano il fondo selezionato sullo stesso campo e lasciano aperta la validazione assoluta e su campi esterni. [Riscontro per gruppo e punteggi usati per scegliere i fattori](NGC288-covarianza-attenuata-due-visite.json).

## Verifica su NGC 104

Le due covarianze fissate su NGC 288 sono state applicate a `j6mf01b1q` e `j6mf95l4q`, due pose ACS/WFC da 340 secondi in F606W di NGC 104. I dati del campo esterno non sono stati usati per stimare il modello. Il confronto usa la stessa griglia di finestre e lo stesso supporto per FLT e FLC. Le aperture accettate sono 1.756 al raggio di 2 pixel e 1.267 al raggio di 4 pixel, contate una volta per coppia FLT/FLC.

Entrambe le covarianze avvicinano la dispersione robusta a 1 rispetto ai soli ERR diagonali in tutti gli otto gruppi. Al raggio di 2 pixel la covarianza completa è la più vicina a 1 in tutti e quattro i gruppi. Al raggio di 4 pixel il modello attenuato dà il risultato più vicino in tre gruppi su quattro.

Il confronto è esterno al campo di stima, ma usa solo due esposizioni dello stesso strumento e filtro. Rimangono da verificare la copertura su altre configurazioni e la calibrazione del rumore assoluto. [Riscontro per esposizione, raggio e prodotto](NGC288-NGC104-covarianza-campo-esterno.json).

## Verifica su N11B in F660N

Il modello congelato su NGC 288 è stato applicato alle quattro coppie ACS/WFC FLT/FLC del programma 9419, due da 348 s e due da 465 s, tutte in F660N. La scelta delle pose deriva dal controllo preesistente sulle due visite. Gli otto FITS provengono dall’archivio pubblico HST/MAST e le quattro impronte FLC coincidono con quelle già registrate. Il modello non è stato ricalibrato.

| Modello | Dispersione normalizzata tra i 16 gruppi | Gruppi più vicini a 1 rispetto agli ERR diagonali |
|---|---:|---:|
| ERR diagonali | 0,972–1,148 | riferimento |
| Covarianza completa | 0,562–0,871 | 0/16 |
| Covarianza attenuata | 0,669–0,943 | 3/16 |

La correzione attenuata è più vicina a 1 della correzione completa in tutti i gruppi, ma sul campo N11B gli ERR diagonali sono più vicini al valore atteso in 13 gruppi su 16. Campo, banda, durata e contesto CRDS cambiano tra le prove: il confronto delimita l’uso del modello trasferito e non isola la causa della differenza. [Riscontro per esposizione, raggio e prodotto](NGC288-N11B-F660N-covarianza-campo-esterno.json) · [Archivio HST/MAST](https://registry.opendata.aws/mast-hst/)
