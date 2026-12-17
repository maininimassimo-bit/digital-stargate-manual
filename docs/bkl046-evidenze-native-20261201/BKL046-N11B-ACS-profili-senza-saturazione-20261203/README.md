# BKL-046 · Profili radiali ACS dopo il controllo della saturazione

Delle 24 combinazioni sorgente–mosaico, cinque sono state escluse perché mostrano flag di saturazione nei FLC ricalibrati. Sono rimasti 19 profili e nove coppie della stessa sorgente tra visite. Le frazioni di luce sono normalizzate all'apertura di cinque pixel. Il calcolo integra i pixel con due suddivisioni, usa un fondo costante e un fondo planare e verifica il caso sintetico con gradiente noto.

| Banda | Coppie rimaste | Differenza visita 02 meno 01 della frazione entro due pixel |
|---|---:|---|
| F550M | 2 | da +7,78 a +7,96 punti percentuali con fondo costante |
| F658N | 3 | da +7,23 a +7,93 con fondo costante, da +7,33 a +8,20 con fondo planare |
| F660N | 3 | da −0,82 a +2,33 con fondo costante |
| F814W | 1 | −4,71 con fondo costante |

Nelle tre sorgenti F658N la seconda visita concentra una frazione maggiore di luce nei primi due pixel con entrambi i modelli di fondo. L'esito riguarda le sorgenti, le aperture e le maschere testate. La misura in F814W si basa su una sola coppia. Restano da verificare la variabilità spaziale, il contributo del ricampionamento e un kernel PSF empirico.

Per riprodurre, eseguire verifica.py con una directory nuova, il runtime Astropy/NumPy e la radice dell'archivio. I ritagli, il contesto HLA e l'esito DQ sono riletti per impronta. Nessuna prova nativa eseguita.