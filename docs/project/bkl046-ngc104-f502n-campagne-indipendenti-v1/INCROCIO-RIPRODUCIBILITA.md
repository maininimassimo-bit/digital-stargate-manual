# BKL-046 · Riproducibilità fra campagne e supporto fotometrico

Incrocio dei riscontri già pubblicati tramite `gaiaDR3`, mantenuto come stringa per preservare tutte le cifre. Ogni riga fonda l'inferenza sullo stesso oggetto, tenendo distinti i risultati delle singole pose lunghe. I tre rapporti ACS usano gli stessi hash del catalogo Gaia e del protocollo astrometrico.

## 47 Tuc ACS/WFC F502N

I record contengono 30 sorgenti distinte in GO‑14398, 10 in GO‑17656 e 19 in GO‑17979 visita 06. GO‑14398 ha sette sorgenti in comune con GO‑17656 e 15 con GO‑17979. Fra le tre sorgenti con almeno una misura valida in GO‑14398, una sola ha record di confronto in una seconda campagna.

| Gaia DR3 | GO‑14398, pixel comuni per posa lunga | GO‑17656 | GO‑17979 visita 06 |
| --- | --- | --- | --- |
| 4689638545290915584 | 431 e 430, entrambe entro il 5% | Nessun record | 412 e 410, supporto insufficiente |
| 4689638987663515520 | 437 entro il 5%, 416 con supporto insufficiente | Nessun record | Nessun record |
| 4689642286190119680 | 429 e 429, entrambe entro il 5% | Nessun record | Nessun record |

Nella seconda campagna della sorgente 4689638545290915584, la prova diagnostica che ignora in memoria il solo bit 4096 porta i due conteggi a 412 e 412, sotto i 428 pixel richiesti. I tre frame di ciascun confronto riportano inoltre un pixel escluso al nucleo e flag residue 16, 32 e 1024. L'esito indica che isolare il solo 4096 è insufficiente per ripetere quella misura. L'assenza di un record per le altre sorgenti lascia indeterminata la ragione dell'esclusione.

[GO‑14398](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/f12a1ea29b4b5fc922dd236d5ec89d8f5499e66d/docs/project/bkl046-ngc104-f502n-campagne-indipendenti-v1/riscontro-carica-14398.json) · [GO‑17656](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/f12a1ea29b4b5fc922dd236d5ec89d8f5499e66d/docs/project/bkl046-ngc104-f502n-campagne-indipendenti-v1/riscontro-carica-17656.json) · [GO‑17979](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/f12a1ea29b4b5fc922dd236d5ec89d8f5499e66d/docs/project/bkl046-ngc104-direct-charge-f502n-v1/riscontro-carica-f502n.json) · [Diagnostica DQ](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/f12a1ea29b4b5fc922dd236d5ec89d8f5499e66d/docs/project/bkl046-ngc104-direct-charge-f502n-v1/riscontro-sensibilita-dq-f502n.json)

## NGC 2808 WFC3/UVIS F814W

Fra i 62 casi esclusi per supporto comune dopo il ricalcolo delle maschere, 61 stanno sotto i 428 pixel richiesti dal minimo del 97% dell'apertura di 441 pixel. L'unico caso sopra soglia è Gaia DR3 5248758109433843072 sulla posa `ib4605gnq`, con 429 pixel e supporto comunque insufficiente. È il caso da usare per localizzare la perdita sul nucleo o sulla traccia satura. I campi diagnostici già pubblicati lasciano aperto quale dei due vincoli fallisca.

[Riscontro con maschere rigenerate](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/f12a1ea29b4b5fc922dd236d5ec89d8f5499e66d/docs/project/bkl046-ngc2808-uvis-f814w-maschere-v1/riscontro-flusso-uvis-maschere.json)

## Disposizione

Il caso ACS già misurato in GO‑14398 fornisce un confronto mirato per uno screening futuro che verifichi prima copertura, nucleo e traccia su tutti i frame. Il caso UVIS consente di affinare la diagnosi per ciascun pixel senza abbassare la soglia. Il riscontro è documentale e aggiunge zero chiusure scientifiche.
