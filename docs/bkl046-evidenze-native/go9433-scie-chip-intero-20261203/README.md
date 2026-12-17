# BKL-046 · Tracciamento delle scie di saturazione sul chip intero

Il controllo segue, sul chip completo, i pixel con bit DQ 256 connessi per lato ai semi entro tre pixel dal centro registrato. Usa i quattro casi esclusi nella [prova a finestra estesa](../go9433-scie-finestra-estesa-20261203/). La diagnosi preserva le impronte del sorgente v762, delle sue dipendenze FITS e del rapporto precedente.

| Visita e sorgente | Pixel connessi | Estensione Y dal centro | Pixel oltre o sul bordo della finestra da 145 px | Pixel con DQ 4352 |
| --- | ---: | --- | ---: | ---: |
| 01, 1071 | 323 | −2…+134 | 120 | 43 |
| 01, 1079 | 345 | +2…+132 | 174 | 36 |
| 95, 284 | 324 | −122…0 | 128 | 35 |
| 95, 1152 | 354 | −132…+32 | 173 | 49 |

Nessuna catena raggiunge il bordo del chip. Tutti i componenti includono pixel con il bit 4096 oltre al 256 e si estendono su sette colonne. Una finestra adeguata rimuoverebbe il troncamento della diagnosi geometrica, ma i flag misti impedirebbero comunque di applicare la regola di fotometria congelata. Le posizioni sono coordinate degli array SCI/DQ e il rapporto separa i flag osservati dalle eventuali cause fisiche. Nessun flusso recuperato e nessuna esecuzione nativa.

Per riprodurre, passare directory di uscita, radice dell'archivio fisico e runtime Astropy/NumPy.
