# BKL-046 MARS — Curva ZTF r e griglia spettrale Gaia

La curva XSPD fissata per la revisione copre 549,69–739,48 nm, entro la griglia XP 336–1020 nm. Il profilo sorgente Palomar/ZTF.r descrive insieme filtro e CCD. Il confronto usa 567 spettri XP pubblici archiviati. Nelle misure per campo entrano 255 sorgenti Orion e 311 M20.

L'integrazione di riferimento valuta il prodotto degli interpolanti lineari dello spettro e della risposta per la lunghezza d'onda, con quadratura a due punti su ogni intervallo fra nodi. Il confronto usa la stessa risposta su due griglie da 2 nm e, come controllo, la pesatura energetica anziché quella fotonica. La colonna riporta lo scarto massimo per campo dopo la rimozione di un solo fattore scalare.

| Variante | Orion | M20 |
| --- | ---: | ---: |
| Risposta sorgente anziché XSPD | 0,000011 pp | 0,000093 pp |
| Risposta campionata a 2 nm, massimo tra due fasi | 0,0099 pp | 0,0481 pp |
| Pesatura energetica al posto della fotonica | 1,283 pp | 4,265 pp |

Il controllo isola la rappresentazione numerica della risposta sugli spettri campionati. Per la prova nativa restano da verificare la curva effettivamente selezionata, la convenzione di integrazione e l'uso della QE ideale previsto dal piano per evitare una seconda pesatura del CCD. Nessuna prova del motore SPFC nativo o della disponibilità di tutte le sorgenti del campione nel catalogo locale.

Due repliche identiche su H:. SHA-256 `2b08f6b6017c6650a009aa0df122080f9976f26a71c53f6b3cb44e8a830bc965`. Nessun avvio PixInsight o chiusura scientifica. [Risposta Palomar/ZTF.r](https://svo2.cab.inta-csic.es/theory/fps/index.php?id=Palomar%2FZTF.r)
