# Quando il fondo nell’apertura non è identificabile

L’esperimento costruisce due fondi lisci che coincidono pixel per pixel nell’anello e differiscono all’interno. Una perturbazione con picco di 2 elettroni per pixel, nulla dal raggio interno dell’anello in poi, aggiunge 87,487 elettroni agli 81 pixel dell’apertura. A parità di conteggio atteso integrato di 7.080 elettroni, i due flussi compatibili sono 600,000 e 512,513 elettroni. Qualunque stima che usa solo i valori dell’anello e quel conteggio ha un errore assoluto massimo di almeno 43,744 elettroni fra i due casi. Il controesempio riguarda questi ingressi e lascia aperto l’uso della forma spaziale della sorgente o di riferimenti indipendenti.

## Limite sul bias sistematico da curvatura

Per un piano ai minimi quadrati con pesi fissati dalla geometria, il codice verifica la riproduzione esatta dei fondi affini. Sia H un limite superiore indipendentemente giustificato della norma operatore dell’Hessiano del fondo, in elettroni per pixel al quadrato, valido sul disco fino al raggio esterno. Il resto di Taylor è limitato in ogni pixel da H volte il raggio quadrato diviso due. Sommare tali limiti in apertura e nell’anello, usando il valore assoluto dei pesi di quest’ultimo, dà un limite sufficiente sul bias sistematico. La colonna quadratica è il massimo esatto nell’ipotesi più stretta di Hessiano costante.

| Geometria | Pesi negativi | Fattore di Taylor da moltiplicare per H | Fattore quadratico esatto | H sufficiente per 8 e⁻ |
| --- | ---: | ---: | ---: | ---: |
| Anello intero | 0 | 5.722,73 | 4.670,73 | 0,001398 |
| Mezzo anello | 63 | 10.305,29 | 7.100,30 | 0,000776 |

Il budget di 8 elettroni riprende la soglia diagnostica del protocollo Moffat. Il limite richiede un fondo privo di contaminanti e copertura completa dell’apertura. Quantifica il solo errore sistematico del modello di fondo e va combinato con l’incertezza della misura. Non si applica ai pesi Huber o a settori selezionati dai dati. Se la sola misura disponibile usa l’anello e manca un vincolo indipendente sulla curvatura, questa geometria non certifica il budget. Il passo osservativo richiede un riferimento indipendente nella regione d’interesse.

Il replay deterministico è stato eseguito due volte con NumPy 2.3.5 e un thread OpenBLAS. Passare a verifica.py il protocollo locale, il protocollo Moffat archiviato con l’impronta indicata in protocollo.json e la directory dei pacchetti Python. Nessuna immagine osservativa, prova nativa o chiusura scientifica deriva da questo test.