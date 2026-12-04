# 30 Dor A/C — provenienza del modello di cielo e controllo sul canale OH

I log ESO e gli header FITS collegano i quattro cubi ai rispettivi 16 grezzi scientifici distinti. A785, A818 e A826 usano tutti subtract-model e gli stessi due ingressi SKY_LINES e SKY_CONTINUUM, ricavati dalla posa del 19 agosto alle 08:39:12.569. Le tre riduzioni A condividono quindi il modello di ingresso, anche se le esposizioni scientifiche sono diverse. C450, osservato il 25 agosto, usa model con frazione 0,2 sulle proprie immagini e il catalogo statico, senza i due prodotti esterni della posa cielo usata per A. Il log C450 proviene dall’allegato DataLink del relativo prodotto.

Quattro ritagli spettrali a campo intero vengono proiettati sulla griglia A826. Il confronto usa flussi FITS in 10⁻²⁰ erg s⁻¹ cm⁻² Å⁻¹ per spaxel. Il contrasto è la seconda immagine meno la prima al canale vicino a 6568,74 Å, meno la media della stessa differenza in due canali laterali. Il controllo varia la semilarghezza spettrale tra 1,25 e 2,50 Å, il campionamento spaziale e la griglia delle tessere. La scala di flusso può restare a 1 oppure essere stimata dalle bande laterali lontane su tessere distinte da quelle valutate. Il test usa un limite prefissato di bassa intensità e basso gradiente nel controllo. I risultati per tessera sono descrittivi.

| Coppia | Contrasto locale bilineare a ±1,25 Å | Contrasto locale bilineare a ±2,50 Å | Posizioni valide nei 25 spaxel |
|---|---:|---:|---:|
| A785 − A818 | +83 | +196 | 25 |
| A826 − A785 | −244 755 | −481 067 | 25 |
| A826 − A818 | −247 040 | −482 057 | 25 |
| C450 − A826 | — | — | 0 |

Il contrasto negativo di A826 rispetto alle pose più brevi permane quindi anche a modello d’ingresso condiviso. Questo lascia aperti effetti di riduzione diversi da posa a posa e la risposta locale alla PSF o al ricampionamento. Le mediane dei controlli di campo per le tre coppie A restano entro circa 7200 unità, includendo tutte le combinazioni di ricampionamento, selezione, traslazione delle tessere e scala.

C450 offre un controllo con un modello di cielo distinto nella striscia di sovrapposizione. Sono disponibili 498 posizioni bilineari fra 5″ e 10″ dal centro del campione e altre 4423 fra 10″ e 60″. Nessuna posizione dei 25 spaxel ha supporto comune. Con la selezione stretta non si riesce a stimare la scala sulle tessere di addestramento. Con la selezione più ampia le scale stimate variano da 0,265 a 0,464, e il contrasto di campo C450 − A826 a ±1,25 Å resta negativo fra −13 048 e −4049 nelle verifiche incrociate. Questa variabilità limita il trasferimento quantitativo di C450 al campione locale. L’eventuale errore di cielo condiviso nelle immagini A non è misurato direttamente nei 25 spaxel.

Due esecuzioni hanno prodotto lo stesso JSON. Ritagli FITS e log sono archiviati su H:. Nessuna prova PixInsight è stata eseguita.

[Confronto fra le quattro pose che compongono A826](../bkl046-30dor-a826-oh-campo-appaiato-20261204/README.md)
