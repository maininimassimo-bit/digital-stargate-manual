# BKL-051 F06 · Collegamento tra trigger-out, tempi di posa e roster

Il ponte di laboratorio collega la calibrazione del trigger-out alla verifica QPC dei 240 slot congelati. Rilegge le impronte del verificatore di calibrazione e di quello temporale. Usa una variante in memoria del controllo temporale che accetta esplicitamente la provenienza da trigger-out calibrato. Il verificatore congelato continua a richiedere la sua provenienza originale.

Le impronte della policy di calibrazione e delle prove devono essere fissate da una fonte di fiducia prima dell'uso. Il ponte controlla che coincidano con quelle del testimone. Verifica le identità dichiarate di camera, firmware, monitor e contatore, la polarità, l'ordine dei fronti, l'identità di connessione e il legame con nome originale e SHA-256 del fotogramma. Mantiene esplicito che i fronti sono trasformati dalla calibrazione e che l'origine fisica non è autenticata dal banco.

I 220 slot con connessione mantenuta usano il relativo intervallo di correzione. I quattro primi fotogrammi dopo riconnessione usano la calibrazione della riconnessione. Per i sedici fotogrammi successivi nei blocchi di riconnessione la variante di laboratorio prende l'inviluppo dei due intervalli. Questo evita di assegnare al singolo fotogramma una condizione più stretta di quella collaudata nel banco. La copertura fisica dei fotogrammi successivi va qualificata sulla camera.

Il banco sintetico ha verificato 240 fotogrammi e 40 pause tra posa precedente e primo fotogramma. La larghezza massima degli intervalli è 0,171401 ms per un estremo e 0,337801 ms per una pausa. Otto controlli negativi coprono impronta della calibrazione, firmware, assegnazione del contatore, sorgente ASCOM, connessione, ordine temporale e hash del fotogramma. Le due repliche hanno SHA-256 a520dd5b7a9a39aa12f38b14fa25c236509c044acbacb4d37789aac71e504236.

Resta da ottenere una calibrazione reale del trigger-out con riferimento ottico, qualificare la copertura temporale e autenticare i registri della QHY695A. Nessuna modifica al verificatore congelato, acquisizione reale o ammissione R4.

[Qualifica del trigger-out](../bkl051-f06-qhy695a-qualifica-trigger-out-20261204/README.md) · [Controllo temporale F06](../bkl051-f06-provenienza-temporale-posa-20261204/README.md)
