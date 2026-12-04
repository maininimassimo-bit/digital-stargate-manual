# BKL-046 · Riscontro Deep47Tuc dei cinque picchi ricorrenti all'1%

Le posizioni GO-9433 delle due visite sono state congelate prima di accedere ai raster di confronto. Sono stati letti dieci intervalli di byte dei mosaici Deep47Tuc del programma HST 11677, cinque in F606W e cinque in F814W. Ogni intervallo è stato riletto dal server e confrontato byte per byte con la copia su H:. Le verifiche locali usano da 7 a 27 sorgenti di riferimento per finestra. Per ogni posizione il massimo filtrato deve distare al più 0,15 arcsec da entrambe le posizioni previste. [Dati e provenienza Deep47Tuc](https://archive.stsci.edu/prepds/deep47tuc/)

| Nucleo GO-9433 | Massimo positivo compatibile in F606W | Massimo positivo compatibile in F814W |
|---|---:|---:|
| 621 | Nessuno | Nessuno |
| 957 | Nessuno | Nessuno |
| 1011 | Nessuno | Entro 0,043 arcsec |
| 1472 | Nessuno | Nessuno |
| 1563 | Entro 0,071 arcsec | Entro 0,087 arcsec |

Le distanze riportate sono le maggiori fra i due confronti per la banda indicata. Il massimo F814W del caso 1011 ha contrasto filtrato circa 33 volte la dispersione robusta locale del raster filtrato. Per 1563 i rapporti descrittivi sono circa 10 in F606W e 33 in F814W. Questi rapporti non sono SNR fotometrici. Tre massimi geometricamente compatibili hanno contrasto negativo e restano esplicitati nel JSON.

Il caso 1563 ha riscontro positivo in entrambe le bande e il caso 1011 in F814W. La classificazione astrofisica richiede ancora misure fotometriche separate e una verifica della sensibilità locale. La mancata rivelazione negli altri tre casi lascia aperta la possibilità di una sorgente debole. Il tasso generale di falsi sdoppiamenti resta aperto. Il protocollo di rilevamento resta al 2% e nessuna prova PixInsight è stata eseguita.

Due esecuzioni hanno prodotto lo stesso SHA-256 del rapporto, EBAD9021715860E482443070A04CC5025F800D6821B0AAA1D90139547673A01A. Il registro delle impronte collega le dieci strisce conservate su H: ai rispettivi intervalli e oggetti MAST.
