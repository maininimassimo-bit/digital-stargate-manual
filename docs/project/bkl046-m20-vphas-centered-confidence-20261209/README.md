# BKL-046 — confidenza VPHAS+ sulla coppia centrata su M20

Le due mappe di confidenza pubbliche provengono dai prodotti associati da ESO DataLink. Si verifica la corrispondenza tra le 32 estensioni CCD, i prodotti completi e i ritagli SODA. I WCS del prodotto e del ritaglio differiscono per una traslazione intera verificata su ogni CCD interessato. I quattro pixel scientifici del ritaglio coincidono con quelli originali prima che la confidenza venga letta agli stessi indici del CCD. Le mappe contengono valori nativi fino a 110 nel campione; i valori non sono troncati e non sono usati come varianze. [Coppia VPHAS+ centrata](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/cd13ed8f37bbc55da5d25f3081ee88f712872e9a)

| Campione | Punti | Coppia finita | Minimo ≥1 | Minimo ≥90 | Minimo ≥100 |
| --- | ---: | ---: | ---: | ---: | ---: |
| Reticolo | 16.641 | 15.724 | 15.651 | 11.489 | 4.214 |
| Centro | 1 | 1 | 1 | 1 | 1 |
| Lacune ZTF per alone | 54 | 54 | 54 | 54 | 11 |
| Lacune ZTF per saturazione | 40 | 36 | 36 | 24 | 5 |

Ogni soglia si applica al minimo dei quattro vicini in ciascuna delle due bande. Due replay dai quattro FITS completi hanno dato lo stesso JSON e lo stesso CSV. Il CSV compresso contiene coordinate, CCD, indici originali e gli otto valori di confidenza per punto, con un verificatore autonomo dei conteggi. I FITS completi sono conservati su H:. Il pacchetto di evidenze, campioni e impronte è verificato su H: e K:.

Il filtro di confidenza qualifica il supporto relativo a questa coppia. Restano da verificare la PSF, il contributo di riga nella banda r e la risposta al continuo. Zero avvii PixInsight e zero chiusure scientifiche.