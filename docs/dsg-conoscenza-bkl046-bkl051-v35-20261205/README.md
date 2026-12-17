# Digital StarGate · Conoscenza BKL-046 e BKL-051 v35

Dieci file di evidenza sono stati riletti byte per byte sugli archivi fisici H e K e ai rispettivi commit GitHub. Due esecuzioni hanno prodotto lo stesso indice. La conoscenza v34 e la matrice v7 sono state ricontrollate per impronta.

| Ambito | Evidenza riprodotta | Verifica residua |
| --- | --- | --- |
| BKL-046 · NGC 288 | Sulla coorte di 64 casi, la rimozione selettiva di DQ 4096 recupera otto casi lavorando sul nucleo e dieci includendo il resto dell'apertura previsto dal test. | Verifica nativa su PixInsight e validità fotometrica. |
| BKL-046 · NGC 104 | Due dark con raw disgiunti confermano l'associazione fra ricorrenza di 4096 e bit 16. Il controllo si ripete a pari durata nelle coppie da 150 e 400 s. Nell'apertura congelata della replica, rimuovere soltanto 8192 ammette sei pixel aggiuntivi e supera la soglia del 97%. | Validità fotometrica dei pixel aggiunti e applicabilità fuori dalle aperture verificate. |
| BKL-051 · F06 | Il piano esteso da 288 pose conserva i 240 slot della candidata base e la transizione di durata ai controlli. Consente due gradi di libertà residui per sessione anche con il termine per il primo blocco. | Revisione, continuità temporale e qualifica sullo strumento. Prova nativa solo con ammissione R4. |
| BKL-046 · A826 | Le 96 tabelle scibasic delle quattro pose sono già legate alle esposizioni originali. Nel controllo corrente il processo del cielo risulta attivo. | Verifica della convergenza del cielo, post-elaborazione e confronto dei cubi. |

Il registro mantiene trattenuta la prenotazione MARS BKL-046 e il processo PixInsight preesistente è ancora presente nella VM. Nessuna nuova prova PixInsight è stata avviata dai controlli di questa versione. La matrice v7 resta aperta per sette famiglie.

- [Conoscenza v34](../bkl046-evidenze-native-20261201/DSG-conoscenza-BKL046-BKL051-v34-20261205/README.md)
- [Dark indipendenti di NGC 104](../bkl046-acs17656-dark-disgiunti-20261205/README.md)
- [Candidata F06 da 288 pose](../bkl051-f06-quartetto-con-riconnessione-preservata-20261205/README.md)
