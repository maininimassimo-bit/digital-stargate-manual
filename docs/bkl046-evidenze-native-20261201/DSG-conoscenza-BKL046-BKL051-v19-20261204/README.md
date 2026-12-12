# Digital StarGate · Conoscenza BKL-046 e BKL-051 v19

L’incremento riconcilia 121 file in 28 commit della PR #659. Tutti i Git blob coincidono con le copie di archivio, 90 su H: e 31 su K:. Le repliche dell’indice coincidono byte per byte.

| Area | Riscontro riconciliato | Verifica ancora richiesta |
|---|---|---|
| BKL-046, 30 Dor A826 e IFU 24 | Le tre segnalazioni ESO sono riprodotte sui grezzi. La proiezione nominale dei pixel segnalati resta separata dal campione dopo il riscontro sul perimetro del campo e una traslazione aggiuntiva fino a ±2 spaxel per asse. A ±4 spaxel la prima posa ammette una sovrapposizione. | Tabelle di pixel storiche, pesi del drizzle o riproduzione indipendente. |
| BKL-046, 30 Dor e doppietto OH | I due master, il grezzo cielo e l’illuminazione sono verificati. Il doppietto OH è osservato in entrambi gli IFU esaminati. I tre cubi A condividono il modello d’ingresso. Il residuo di A826 resta molto più marcato nel campione che nel controllo differenziale di campo. C450 usa un modello distinto e non copre il campione. | Ricostruzione del modello di sottrazione e dei contributi locali, quindi verifica scientifica. |
| BKL-046, matrice di chiusura | La matrice archiviata conserva sette famiglie aperte, 25 assi e 19 criteri riservati all’Owner. | Riscontri indipendenti e prove native secondo i criteri delle famiglie. |
| BKL-051, pausa e cambio di durata | Il piano da 240 pose confonde l’ordine con i contrasti sul cambio di durata. La variante di laboratorio recupera i contrasti stimati quando l’analisi include l’ordine. La deriva quadratica resta un controllo di sensibilità. | Revisione del disegno operativo, dati attestati della camera e verifica della deriva misurata. |
| BKL-051, riconnessione | La variante da 336 pose verifica in laboratorio 56 blocchi distinti, gli header, gli SHA-256 e i tempi sintetici. Il censimento storico ne indicizza 40. | Revisione del nuovo censimento, confronto dei tempi fisici, fiducia di produzione e ammissione R4. |

Su DSG-Shared, R4 trattiene ancora la prenotazione MARS v12. Alla verifica l’emittente è fermo, l’istanza PixInsight è nella sessione interattiva e la ricevuta di rilascio è assente. Il preflight archiviato BKL-051 verifica 158 file e resta senza esito operativo positivo. Il collaudo da 336 pose usa soli XISF sintetici. L’aggiornamento non ha avviato PixInsight e registra zero chiusure scientifiche.

- [Conoscenza v18](../DSG-conoscenza-BKL046-BKL051-v18-20261204/README.md)
- [Matrice di chiusura BKL-046](../../project/bkl046-matrice-chiusura-riscontri-v3-20261204/README.md)
- [Proiezione IFU 24 e impronta](../../project/bkl046-30dor-a826-proiezione-ifu24-impronta-20261204/README.md)
- [Modelli di cielo 30 Dor](../../project/bkl046-30dor-oh-modelli-cielo-e-controlli-20261204/README.md)
- [Analisi F06 corretta per ordine](../../project/bkl051-f06-analisi-corretta-ordine-20261204/README.md)
- [Ingresso F06 di laboratorio per la riconnessione](../../project/bkl051-f06-riconnessione-ingresso-laboratorio-20261204/README.md)
