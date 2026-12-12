# BKL-051 F06 · Separare primo fotogramma, pausa e cambio di durata

Nelle serie storiche di 20 dark, tutte le quattro prime pose dei gruppi seguono intervalli di 9,33–36,79 s. Le 16 successive seguono intervalli di 6,02–6,29 s. Non c’è sovrapposizione fra gli intervalli osservati. Qualsiasi soglia nell’intervallo aperto fra l’ultimo valore del gruppo breve e il primo del gruppo lungo separa completamente le prime pose dalle altre. Il rapporto storico quindi non permette di attribuire la struttura per riga all’ordine, alla pausa o al cambio di durata. Due prime pose seguono un dark già presente nell’archivio selezionato e due seguono un flat. Questi sono intervalli fra pose conservate, senza telemetria continua.

La proposta di acquisizione usa due sessioni, con 16 blocchi connessi per sessione e quattro controlli di riconnessione per sessione. Incrocia pausa breve/lunga con durata invariata/cambiata. Ogni combinazione occupa tutte e quattro le posizioni d’ordine e usa entrambe le durate obiettivo due volte in ogni sessione. Registra la pausa effettiva, l’identità della camera, gli eventi del driver e tutti i fotogrammi. La scelta delle due durate e delle pause va confermata sull’hardware prima di acquisire. Il confronto primario usa la proiezione del primo profilo per riga contro la mediana delle quattro pose successive nello stesso blocco.

Lo script verifica le impronte del rapporto storico, la copertura degli intervalli e il bilanciamento del disegno. Le due repliche producono lo stesso SHA-256. La prova non stima una durata minima di attesa, non qualifica una regola di esclusione e non avvia PixInsight.

## Percorso di verifica

Il disegno distingue pausa, durata e riconnessione. Il controllo dei log verifica l’ordine pianificato e gli stream. L’incrocio XISF verifica i tempi e gli header. La misura conclusiva usa i pixel e il profilo storico dei bias. I collaudi di questo percorso usano acquisizioni sintetiche. Restano necessari i fotogrammi originali controllati, le attestazioni sul sensore e sull’orologio e le autorizzazioni operative previste da F06 e R4.

- [Cronologia dei dark originali di settembre](../BKL051-F06-ordine-timing-struttura-M51-20261204/README.md)
- [Controllo dei log di acquisizione](../BKL051-F06-telemetria-protocollo-20261204/README.md)
- [Confronto con gli header XISF](../BKL051-F06-telemetria-header-XISF-20261204/README.md)
- [Misura della struttura per riga](../BKL051-F06-profilo-primo-frame-controllato-20261204/README.md)
