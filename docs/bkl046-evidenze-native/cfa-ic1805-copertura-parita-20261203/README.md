# BKL-046 · IC 1805, copertura dopo il taglio sulle parità verdi

Il controllo usa il taglio G1/G2 già fissato a 0,30 pixel. Unisce cinque rapporti per gli identificativi stellari del riferimento congelato. Le celle sono quelle del catalogo stellare originale.

| Campione | Associazioni prima e dopo | Stelle prima e dopo | Minimo di celle in una posa, prima e dopo |
| --- | ---: | ---: | ---: |
| Associazioni con entrambe le parità | 2.003 → 1.075 | 77 → 75 | 15 → 10 |
| Sottoinsieme Gaia | 1.123 → 630 | 42 → 41 | 12 → 7 |
| Gaia e stelle di verifica del confronto a raggio comune | 619 → 378 | 21 → 21 | 6 → 4 |

La copertura aggregata conserva le stesse celle in ciascun campione. Nel sottoinsieme Gaia ogni posa perde almeno una cella. Delle 32 stelle usate per verificare i profili dei tre kernel, 21 hanno almeno un’associazione Gaia e tutte e 21 conservano almeno una posa dopo il taglio. Le 336 misure di profilo associate a queste stelle provengono dagli stack originali. Per misurare l’effetto sui kernel occorre ricostruire gli stack con la nuova selezione per posa e ricalcolare supporto e PSF.

Due esecuzioni hanno prodotto lo stesso rapporto. Per riprodurre usare verifica.py con i rapporti delle parità verdi, Gaia, stelle, profili IC 1805 e risoluzione IC 1805, in questo ordine, seguiti da un nuovo percorso di output. [Verifica astrometrica precedente](../cfa-ic1805-parita-gaia-20261203/README.md)
