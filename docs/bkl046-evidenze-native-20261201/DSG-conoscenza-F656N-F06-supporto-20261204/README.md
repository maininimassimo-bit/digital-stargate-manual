# Digital StarGate · File di conoscenza v6

L'indice collega la v5 e otto nuovi riscontri. I nove file sono stati riletti dagli archivi H: e K:, dal commit che li ha pubblicati e dalla revisione fissata della PR #659. [Indice con commit e SHA-256](conoscenza.json)

## BKL-046 · Copertura fotometrica F656N

| Campo e controllo | Esito |
| --- | --- |
| S308, 20 coppie e DQ a 3 px | Migliori conteggi 7 / 5 / 5. Ignorare un solo flag resta insufficiente. |
| HH 399, 11 coppie e DQ a 3 px | Undici coppie geometricamente ammissibili sui due chip. Dopo DQ il miglior conteggio è 14 / 7 / 5. |
| NGC 6440, 420 coppie del programma 13410 e 120 fra programmi | Massimi di 17 e 12 stelle integre per lo zero point, a fronte di 20 richieste. |

Gli esiti delimitano i campi utilizzabili per la verifica fuori campione degli intervalli di flusso. Il criterio richiede un campione con supporto effettivo sufficiente dopo i ritagli e le maschere, una calibrazione indipendente e una stima della copertura. I conteggi raccolti sui due chip restano prove di fattibilità.

## BKL-051 · Flat M51 e calibrazione fisica

Le cinque coppie disgiunte del disegno F06 e le 40 combinazioni descrittive aggiuntive usano gli stessi dieci flat. Lo scarto regionale dopo stima della scala fuori regione arriva a 133 ppm nelle cinque coppie e 154 ppm nell'insieme. La struttura spaziale dei residui è misurata e le correlazioni fra mappe sono conservate insieme al confronto traslato.

Le 30 coppie del confronto flat/bias delimitano la calibrazione trasferibile. La dispersione descrittiva nei bias è 18,98 ADU. L'intercetta estrapolata dai flat è 8.028 ADU², contro 360 ADU² misurati nei bias acquisiti 206 giorni dopo. Guadagno, rumore di lettura in elettroni e controlli nulli qualificati restano aperti. Il confronto fisico richiede nuove acquisizioni controllate e una replica indipendente.

Per la candidata F06 il preflight operativo richiede trust attestato di produzione, congelamento del soggetto risultante, ARB e RQ, autorizzazione operativa e supervisore qualificato. L'avvio resta subordinato all'ammissione R4.

## R4 e chiusura

Su DSG-Shared, le due letture del registro confermano che MARS v12 è trattenuta e che la ricevuta di rilascio è assente. PixInsight PID 12004 è ancora presente e il servizio emittente è fermo. Il recupero richiede l'autorizzazione sul soggetto fissato, una sola chiusura ordinaria e la verifica dell'uscita prima della riconciliazione sotto blocco esclusivo.

Restano aperte sette famiglie, 25 assi scientifici e 19 criteri finali. La consegna storica v1.146 comprende 675 rapporti verificati su GitHub e 33 preservati nello ZIP su H:. Il trasferimento dei residui e la ricostruzione verificata dalla destinazione restano aperti.