# BKL-046, trasferimento della stima del fondo da RED a CLEAR1 TV4

Il test usa 12 FITS e 12 etichette MRI CLEAR1 FLAT24 del 27 febbraio 2003. Le sequenze BB e FS hanno integrazioni di 503,5 e 1.003,5 ms. Appartengono alla stessa sessione CLEAR1, distinta da RED. Il confronto conserva la geometria, il campionamento delle aperture e i modelli di fondo RED. Per ciascuna sequenza due coppie stimano la varianza e la terza resta riservata. Le rotazioni delle coppie e le quattro fasi riutilizzano gli stessi frame.

## Mezzo pixel sui due assi, coppia riservata principale

| Dati | Superamenti oltre 1,96 sigma con gli altri otto riquadri | Con la stessa riga | Errore mediano con gli altri otto, DN | Con la stessa riga, DN |
| --- | ---: | ---: | ---: | ---: |
| BB grezzi | 4,904% | 4,889% | 2,596 | 1,333 |
| BB con overscan per quadrante | 7,526% | 8,206% | 36,299 | 22,991 |
| FS grezzi | 5,017% | 5,060% | 5,620 | 9,729 |
| FS con overscan per quadrante | 55,201% | 55,159% | 1.620,148 | 1.529,083 |

Ciascuna riga usa 7.056 aperture. In BB con overscan il modello per riga riduce l'errore mediano in tutti e 12 i confronti fra fase e coppia, ma aumenta i superamenti in nove. In FS con overscan abbassa i superamenti in dieci confronti su dodici, mentre sul grezzo il segno cambia tra le coppie. La scelta del modello dipende dalla sequenza, dall'overscan e dalla metrica. Il conteggio osservato descrive il campione e non stima una copertura nominale. Le diverse condizioni fra BB, FS e RED impediscono di attribuire l'effetto al solo filtro.

La misura è riproducibile con Python, NumPy e Astropy. Fornire a misura.py la radice del runtime, la directory del fascicolo originario CLEAR1, il programma misura.py della prova RED e protocollo.json. Lo ZIP originario CLEAR1, con i FITS e le etichette, ha SHA-256 9c4024cb47afb4f7a6ae1a5902f186dcd7edc0e4aee5a2df539953bbcf4541a1. Il programma controlla SHA-256, MD5 PDS e associazione FITS-etichetta prima delle misure. Due esecuzioni hanno prodotto lo stesso output. Nessuna prova nativa o chiusura scientifica.

[Fascicolo CLEAR1](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/b8fe5afb604ea8ee954e68bd6a0e6fbd38e24ae4) · [Metodo RED](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/8760043ad827437283d957469248107afe145e02)
