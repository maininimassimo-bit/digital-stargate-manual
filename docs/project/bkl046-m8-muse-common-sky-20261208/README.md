# M8 · Previsioni NB659 nelle sovrapposizioni MUSE

I tre FITS MUSE vengono confrontati sullo stesso reticolo ICRS con passo di 1″. Ogni campione usa interpolazione bilineare sui quattro vicini validi in entrambi i cubi. Prima del ripiegamento si interpola sul reticolo spettrale comune fra 6500 e 6648,75 Å in aria. Questa scelta è fissata dagli estremi degli header. Le origini native differiscono di meno di 0,028 Å. Si usa il peso fotonico della curva di laboratorio NB659 del segmento B sulla porzione misurata.

I blocchi da 4″ richiedono almeno 12 campioni comuni. La tabella riporta il rapporto del secondo sul primo puntamento per i soli blocchi positivi in entrambi e la mediana dello scarto simmetrico |A−B|/(|A|+|B|), calcolata sui blocchi a denominatore non nullo, inclusi quelli di segno opposto. Gli identificativi di prodotto nel rapporto non sono le date effettive di posa.

| Coppia di prodotti | Campioni comuni | Blocchi alle due fasi | Mediane dei rapporti NB659 | Mediane dello scarto simmetrico |
| --- | ---: | ---: | ---: | ---: |
| 1 settembre → 30 agosto 2023 | 382 | 15 / 16 | 1,47 / 2,23 | 0,423 / 0,384 |
| 1 settembre → 31 agosto 2023 | 422 | 29 / 15 | 0,51 / 0,62 | 0,683 / 0,788 |
| 30 → 31 agosto 2023 | 36 | 2 / 2 | 0,67 / 0,58 | 0,208 / 0,277 |

Il disaccordo è presente tra i cubi MUSE senza usare la fotometria VPHAS+ come riferimento. I rapporti sui soli blocchi positivi mostrano anche sensibilità alla fase della griglia e a denominatori piccoli. Le due fasi riusano i campioni. Il confronto riguarda le zone di sovrapposizione e lascia aperto il contributo di PSF, riduzione, fondo e risposta strumentale nella calibrazione del diffuso. Nessuna prova PixInsight.

Per riprodurre usare verifica.py con il runtime NumPy/Astropy, la directory dei FITS fissati, la curva segmenti.json e un nuovo output. Due esecuzioni hanno prodotto rapporti con lo stesso SHA-256. [Misura precedente delle righe](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/296db426c909e8eadca84ec50bfbcf585fb0a060/docs/project/bkl046-m8-muse-nb659-resolved-lines-20261208/riscontro.json)
