# Separabilità dei modelli Hβ e Hα nella posa HST G280 di NGC 1850

Il controllo usa DQ ed ERR della posa originale IBCH01VHQ e i tracciati già verificati. Nelle finestre da 9 × 11 pixel, il modello della riga è una gaussiana integrata sui pixel e centrata sul tracciato della sorgente 617. Per ciascuna colonna sono libere le ampiezze dei contaminanti e il fondo costante. La frazione di informazione corrisponde al quadrato della norma pesata del modello della riga dopo la proiezione ortogonale ai termini liberi, diviso per la norma quadrata del modello sugli stessi pixel DQ=0 prima della proiezione. Sono state provate 27 combinazioni di larghezza e scostamento verticale per riga.

| Riga | Pixel DQ=0 con ERR positivo | Massa geometrica del modello rimasta | Informazione conservata modellando tutti i contaminanti elencati |
| --- | ---: | ---: | ---: |
| Hβ | 53/99 | 23,6–39,5% | 0,00017–2,27% |
| Hα | 99/99 | 100% | 2,42–56,55% |

Nel caso centrale Hβ conserva circa lo 0,0090% dell'informazione del modello sui pixel utilizzabili. Con il solo contaminante più vicino e il fondo libero per colonna conserva circa lo 0,175%. Per Hα il caso centrale con entrambi i contaminanti conserva il 18,13%.

Queste frazioni descrivono l'identificabilità locale sotto le ipotesi dichiarate. Il controllo non adatta i valori di flusso SCI e non misura i contributi effettivi dei contaminanti. Non vengono inclusi ordini o sorgenti assenti dall'inventario già congelato. L'esposizione resta esclusa dalla validazione spettroscopica indipendente di Hβ e Hα.

Eseguire verifica.py indicando la cartella della verifica G280 precedente e un nuovo JSON. Due esecuzioni hanno prodotto SHA-256 0550eb3de8947d0220bdf6b7c28bc9b4e630eea2f8e37bf84975905d25d2b901.
