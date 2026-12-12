# Verifica geometrica dei master bias DECam S12

Le intestazioni dei tre master dichiarano 20, 30 e 20 ingressi. Nelle rispettive finestre del catalogo sono stati riconciliati 10, 27 e 20 grezzi. I 13 ingressi assenti da quelle ricerche restano elencati come irrisolti. Per ciascun master sono stati acquisiti il primo e l'ultimo ingresso fra quelli riconciliati. I sei estratti S12 hanno superato i controlli FITS per l'HDU immagine.

Su ogni posa singola, tutti i 48 settori selezionano il ritaglio di quattro pixel per lato senza ribaltamenti, ma nessuno raggiunge la correlazione minima fissata a 0,30. La correlazione massima è 0,2793. Il controllo supplementare media le due pose selezionate dopo l'overscan e conserva lo stesso criterio. Superano il criterio 9 settori su 24, con correlazioni da 0,170 a 0,346. Le repliche di entrambi i controlli coincidono.

La geometria candidata è coerente con quella del dome flat, ma la registrazione del bias non è ancora qualificata per la sottrazione sulle pose scientifiche. Il controllo non ha applicato alcuna correzione ai FITS e non è una prova nativa.
