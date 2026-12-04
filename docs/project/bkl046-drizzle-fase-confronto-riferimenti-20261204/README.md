# BKL-046 · Inversioni di fase Drizzle in Orione e N11B

Il confronto rilegge due calcoli Drizzle 2.2.0 e abbina 240 coppie che differiscono solo per la fase di griglia, zero o mezzo pixel. Dentro ogni coppia lo spostamento e la misura sul rivelatore coincidono. La quantità confrontata è lo scarto fra ricostruire sulla mappa traslata e muovere la sola apertura sulla griglia fissa. Un'inversione entra nel conteggio quando i due segni sono opposti e superano, a ciascuna fase, il doppio della variazione osservata passando da 48 a 96 suddivisioni. Il margine descrive la sensibilità numerica del campione.

| Campo e spostamento | Inversioni | Mediana dello scarto assoluto tra fasi |
| --- | ---: | ---: |
| Orione F658N, WCS nominale | 53/88 | 0,172 pp |
| Orione F658N, soluzione leave-one-out | 48/88 | 0,124 pp |
| N11B F658N, da Gaia al centro misurato | 10/16 | 0,159 pp |
| N11B F660N, da Gaia al centro misurato | 8/16 | 0,515 pp |

Lo spostamento di controllo ricavato da Orione produce 14 inversioni su 16 in ciascuna banda N11B. Le pose, le sorgenti e le configurazioni si ripetono all'interno dei gruppi. Le frequenze descrivono questo campione.

Per ridurre le ripetizioni, la coppia N11B F660N j8dj01xiq è il primo caso discriminante già presente nel pacchetto portabile. Con raggio 0,25″, pixfrac 0,7 e scala 0,025″ per pixel, l'interazione passa da −4,050 a +3,843 pp. Il suo spostamento coincide esattamente con quello del riferimento portabile, il cui contrasto differisce di meno di 0,00006 pp. Per Orione F658N il ritaglio j8mf01euq con spostamento leave-one-out dà +1,044 e −1,025 pp a scala 0,05″, a parità di raggio e pixfrac. Il ritaglio di Orione passa il controllo DQ a entrambe le fasi nel piano di riferimento. Per quel confronto di Orione resta da preparare il file XDRZ con la traslazione specifica.

La replica offline ha restituito lo stesso rapporto. Le coppie riducono la prima sequenza richiesta dopo ammissione R4. La validazione PixInsight e il confronto con l'incertezza fisica del centro restano aperti. [Rapporto](riscontro.json)
