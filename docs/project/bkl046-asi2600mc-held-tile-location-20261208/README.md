# ASI2600MC · Fondo dei flat stimato escludendo interi riquadri

Il calcolo riproduce il rapporto delle sette coppie di flat. La varianza di ciascun riquadro continua a essere stimata sulle altre sei coppie con propagazione dei pesi condivisi. Per prevedere il fondo della coppia esclusa si confrontano zero, mediana dalle altre coppie sullo stesso riquadro, mediana degli otto riquadri complementari e piano sugli stessi otto riquadri. La stima viene fatta separatamente per fase e parità Bayer. Le somme sul riquadro di verifica entrano solo nella valutazione.

| Modello per il fondo | Escursioni oltre 1,96 sigma a fase nulla | Escursioni a mezzo pixel sui due assi |
| --- | ---: | ---: |
| Zero | 24,47% | 31,95% |
| Stesso riquadro, altre coppie | 27,99% | 38,34% |
| Mediana degli altri riquadri della coppia | 7,89% | 10,57% |
| Piano sugli altri riquadri della coppia | 8,24% | 11,01% |

A mezzo pixel, la mediana degli altri riquadri riduce le escursioni in tutte e sette le coppie. Le percentuali corrette per coppia restano fra il 5,61% e il 15,99%. La stima ottiene un miglioramento prestando attenzione alla stessa acquisizione e lascia una differenza residua rispetto alla soglia nominale. La mediana sulle altre coppie peggiora il risultato aggregato.

Il controllo copre nove riquadri, quattro parità e una sola dose illuminata. I riquadri della medesima coppia condividono le esposizioni. Restano aperti la copertura statistica, la risposta a dosi diverse e gli operatori nativi. Nessuna prova QHY o PixInsight.

Il programma riproduce esattamente il rapporto precedente e genera il JSON integrale. La copia compressa pubblicata contiene i byte del JSON verificati in entrambe le esecuzioni. [Rapporto delle coppie di flat](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/769e828fc5a45513cd5f79167a1f9d7b8659d92d)
