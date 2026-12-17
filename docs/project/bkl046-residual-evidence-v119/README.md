# BKL-046 ? PSF circolare ed ellittica su pixel osservati di P330E

Ho applicato entrambe le griglie alle stesse maschere WFC3 congelate. Il test comprende 22 esposizioni appaiate in 11 coppie e quattro visite dello stesso bersaglio. La selezione lascia fuori 66 pixel validi del nucleo, scelti per geometria e qualita' DQ nella posa associata. Il fit usa la SCI della posa di verifica sui pixel rimasti, pesata per ERR. I valori SCI della posa associata non entrano nella stima.

| Banda | Pose | Errore mediano circolare | Errore mediano ellittico | Pose con errore ellittico minore |
|---|---:|---:|---:|---:|
| F438W | 8 | 3,77% | 2,50% | 4 |
| F606W | 6 | 5,10% | 6,11% | 2 |
| F814W | 8 | 4,53% | 4,27% | 5 |

Gli errori sono RMSE sui pixel esclusi, normalizzati al picco del nucleo misurato. I due fit usano la stessa griglia di centro con passo di un quarto di pixel, le stesse famiglie, larghezze, ampiezza e fondo. La griglia ellittica comprende anche le forme circolari. L'effetto varia fra le bande. Le quattro visite condividono lo stesso bersaglio e questo risultato non misura l'accuratezza assoluta di flusso o centro.

Il replay riproduce byte per byte le predizioni e il riepilogo. Un programma indipendente ricostruisce gli errori partendo dai 66 valori accantonati e dalle predizioni. Per estendere l'esito servono campi ed esposizioni con riferimento astrometrico e fotometrico indipendente e la prova nativa ammessa. PSF_PIXEL/1 e PSF_PIXEL/2 restano aperti.
