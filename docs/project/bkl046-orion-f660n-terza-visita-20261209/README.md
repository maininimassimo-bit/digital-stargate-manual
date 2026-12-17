# BKL-046 · Controllo dell'anomalia F660N con la visita 04 di Orione

Dei 676 centri del confronto iniziale, 233 ricadono nell'area utile di tutti e tre i puntamenti con WCS completa. Le visite 02 e 06 usano il chip 2, mentre la 04 usa il chip 1. Le posizioni X mediane dei centri sono rispettivamente 3.647, 1.315 e 500 pixel nelle visite 02, 04 e 06. Dopo le maschere DQ=0 e la soglia d'apertura dell'80%, restano 208 aperture con sfocatura di 1″, tutte positive nei sei gruppi banda-visita.

| Rapporto tra visite | F658N mediano | F660N mediano | Quoziente differenziale mediano |
|---|---:|---:|---:|
| 04/02 | 0,977 | 1,009 | 1,035 |
| 06/02 | 0,999 | 0,632 | 0,632 |
| 06/04 | 1,021 | 0,620 | 0,608 |

In questa regione comune la visita 06 è quella con brillanza F660N più bassa rispetto alle altre due. Le differenze di qualche punto percentuale nel controllo F658N sono distinte dalla caduta di circa il 37–38% nelle mediane F660N. La visita 04 introduce un cambio di chip. Il risultato localizza l'anomalia nel confronto di posa su questa regione, senza identificare il meccanismo né misurare la passabanda locale. La mediana 06/02 del confronto precedente includeva 676 aperture e quindi descriveva una regione più ampia. [Confronto precedente](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/39a35826eeafe939b38e941bb4423c23544461d7)

I quattro nuovi FITS integrali sono sul disco H: con verifica SHA-256 e confronto degli header MAST già acquisiti. Il volume di archivio su K: non ha spazio per il secondo set FITS integrale. Il rapporto, il codice e il manifesto sono archiviati su entrambi i dischi.
