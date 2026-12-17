# BKL-046 · VPHAS+ Hα/r/i nella stessa sequenza

La posa i_SDSS ADP.2015-05-11T10:19:10.143 è iniziata alle 02:46:15 UTC. Le pose NB_659 e r erano iniziate circa 19,4 e 8,8 minuti prima. I tre FITS e le rispettive mappe di confidenza sono letti sullo stesso cielo. Per il filtro i, tutti i 34.082 campioni confrontabili concordano esattamente tra FITS ESO e ritaglio SODA. Si richiede lo stesso CCD nelle tre bande e confidenza almeno 90. Con gli stessi vincoli ZTF e PS1 r restano 1.040 celle, 23.369 campioni e 323 pixel SHASSA distinti. Si usano medie a supporto fisso in entrambe le aggregazioni.

| Apertura larga | ZTF–NB_659, piano | Piano + i | Piano + r | Piano + r + i |
| --- | ---: | ---: | ---: | ---: |
| Centrale | 0,72 | 0,23 | 0,07 | −0,03 |
| Periferica | 0,64 | 0,20 | 0,17 | 0,12 |

I valori sono correlazioni di rango sui quadranti esclusi dall'addestramento. Con r e i insieme, NB_659–SHASSA resta circa 0,12 al centro e 0,50 in periferia. Aggiungere i al modello con r riduce da 724 a 638 la somma degli errori quadrati NB_659 nei quadranti esclusi. La banda i dà quindi informazione sul fondo indipendente dal solo r nel modello adottato. I pixel SHASSA possono essere spazialmente correlati, le bande hanno risposta angolare diversa e le covariate sono misure di banda larga. Il test non consegna un continuo diffuso calibrato o una misura locale di [N II].

Due replay hanno prodotto gli stessi byte. L'archivio H/K conserva il codice, le impronte e i DataLink. I FITS completi e i ritagli sono conservati su H:. Il criterio scientifico resta aperto.

- [VPHAS+, sequenza osservativa Hα/r/i](https://www.vphasplus.org/survey.shtml)
- [DataLink ESO della posa i](https://archive.eso.org/datalink/links?ID=ivo://eso.org/ID?ADP.2015-05-11T10:19:10.143)
- [Qualifica precedente della coppia Hα/r](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/95e31a8023ab6be4134dbc92d2b1809fd31027fa)
