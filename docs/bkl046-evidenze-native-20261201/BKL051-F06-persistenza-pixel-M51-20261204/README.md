# BKL-051 F06 · Persistenza dei pixel a semivarianza elevata

Il controllo usa i 60 XISF UInt16 originali del piano fotonico M51, con dieci bias di ottobre e 50 flat di marzo in cinque filtri. Fissa le impronte del piano, dei file e degli header. In ciascun gruppo usa le cinque coppie disgiunte del disegno. Le prime tre coppie sono temporalmente precedenti alle ultime due. Per ogni pixel stima il quadrato della differenza, dopo avere sottratto la media della differenza per l'intero frame, diviso due.

Il controllo sceglie i pixel con semivarianza più alta in una metà e misura la loro quota della semivarianza totale nell'altra metà. Ripete a ruoli invertiti. La quota per otto versioni traslate della stessa selezione è riportata come riferimento descrittivo.

| Serie | Quota a verifica dello 0,1% selezionato, prime → ultime | Quota a verifica, ultime → prime | Pixel che ricompaiono fra i primi 5.944 |
|---|---:|---:|---:|
| Bias | 0,0992% | 0,0993% | 2 |
| Flat Blu | 0,1018% | 0,1009% | 4 |
| Flat Green | 0,0998% | 0,1001% | 4 |
| Flat Hα | 0,0992% | 0,1004% | 3 |
| Flat L-Pro | 0,1001% | 0,1019% | 5 |
| Flat Red | 0,1024% | 0,1012% | 6 |

La selezione estrema contribuisce nelle coppie riservate in proporzione simile all'area selezionata e ai controlli traslati. Il riscontro non sostiene che una piccola popolazione persistente di pixel ad alta semivarianza spieghi lo scarto fra bias e flat. Gli originali coprono due epoche distanti 206 giorni e serie con livelli e filtri diversi. Restano aperti la verifica su acquisizioni controllate e l'eventuale trasferibilità della calibrazione. Nessun pixel è stato escluso dal calcolo operativo e nessuna nuova prova PixInsight è stata eseguita.

Le due repliche sul K fisico hanno prodotto lo stesso SHA-256, 37343BDF2AC14D91F9CDC5ADE1048C9559422DEE708FDF27E39674598E41600F.
