# BKL-051 F06, errori di decodifica XISF su M51

I dieci XISF congelati sono stati verificati tramite impronta, hash dell'intestazione, byte order e dimensioni. Il ricalcolo usa i moduli JavaScript fissati per il piano e l'oracolo Python fissato, con il fattore di tolleranza 128 già approvato. Le cinque coppie nominali sono accettate. Le alterazioni sono applicate ai pixel in memoria. [Prova di orientamento precedente](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/906e740a65c0e248b57a8f753ca6dde742f38bb0)

Sono respinte cinque letture con divisore 65536 direttamente dal controllo JavaScript che impone la griglia dei campioni nativi. Sono inoltre respinte dall'oracolo cinque letture big-endian e cinque traslazioni cicliche di un campione nel vettore lineare. La lettura big-endian altera anche le medie a pieno fotogramma. La traslazione ciclica conserva i riepiloghi globali e altera le medie di tutte e nove le regioni di ogni coppia.

Per riprodurre, passare a esegui.cjs la directory del materiale M51 e il rapporto dell'oracolo intero. Passare a confronta.py il rapporto dell'oracolo, il JSON prodotto da Node e lo stage F06 fissato. I risultati si riferiscono alla catena di confronto offline. Il lettore nativo e l'accettazione scientifica restano soggetti alla prova ammessa da R4.
