# Manciano · E01–E03 · Avvisi SMS

18 dicembre 2026, ore CET. Aggiornamento del [verbale ter-A](TerA.md). [Checklist di verifica](Visita-Manciano.md).

**Evidenza successiva** · [Avvio del Pi e del router a pochi secondi di distanza](FB.md).

## E01 · Ricostruzione

Il kernel colloca il riavvio alle **13.51.50 CET** (btime e uptime concordi). La prima stima RMS delle 13.51.56 differisce di sei secondi. La voce di causa sconosciuta del 17 dicembre precede gli eventi del mattino del 18 anche per ID di inserimento. Non è attribuibile a questo riavvio.

| Ordine nel registro persistente | Interpretazione |
| --- | --- |
| 41046 | Ultima voce precedente, DHCP alle 12.36.19 CET. RMS risponde ancora alle 13.49.27. |
| 41047–41055 | Orologio arretrato al 9 dicembre. Inizializzazione DHCP, SIM1 e porte, passaggio temporaneo su mobile, uscite disattivate. Usare l’ordine di inserimento. |
| 41056 | Ora riallineata, modifica di Events Reporting alle 13.53.48, 118 secondi dopo l’avvio. Il registro non identifica chi abbia riscritto il file. |
| 41057 | Rientro su WAN cablata alle 13.53.54. |

**Causa non determinata.** La sequenza indica una ripartenza del sistema, non un semplice cambio SIM. La modifica registrata delle notifiche è successiva. Non risulta un comando di riavvio nel registro dispositivi RMS consultato. Il riavvio periodico ha orario 13.00 senza evidenza di esecuzione e il controllo ping è disabilitato. Il watchdog web è attivo ogni cinque minuti e può riavviare il router dopo 15 tentativi falliti. La [verifica dello script](E05.md) esclude il ciclo delle 13.50 perché richiede almeno 70 minuti. Manca la richiesta esplicita che compare per altri episodi, l’ultima il 9 dicembre. Il registro volatile disponibile parte dalle 16.16.05. Le sole righe di inizializzazione watchdog nel kernel non provano un intervento.

Prima di cambiare soglie, confrontare UPS, alimentazione del router e uptime degli altri apparati fra 13.49 e 13.55. Una ripartenza simultanea indirizzerebbe verso la sorgente condivisa. Se solo il router si è riavviato, controllare alimentatore e connettori e valutare un registro remoto per distinguere blocco, watchdog e riavvio comandato. Verificare anche la sincronizzazione delle regole con RMS dopo il prossimo avvio presidiato.

Il registro conferma il passaggio a SIM2 alle 14.14.03 per errore dati e il rientro alle 14.45.24 per timeout. La commutazione ha funzionato anche in assenza delle regole. Nessuna prova del recapito degli avvisi in quel periodo.

## E02 · Ripristino selettivo

Alle 16.22 il file conteneva ancora un solo carattere di fine riga. Dalla copia delle 11.22 sono state selezionate le due azioni SMS. La prima verifica in area temporanea ha rilevato un prefisso internazionale aggiuntivo. Dopo aver riprodotto il formato nazionale originale, la verifica SHA-256 e la lettura di due sezioni UCI sono riuscite. Sostituzione atomica alle 16.25.19 subordinata al file ancora vuoto e all’assenza di modifiche UCI pendenti.

| Evento | Azione abilitata |
| --- | --- |
| SIM1 → SIM2 | Una regola SMS |
| SIM2 → SIM1 | Una regola SMS |

Zero azioni email e zero azioni di notifica RMS in questo file. Gestione RMS attiva. Invariati i limiti e il failover. Nessun SMS sintetico, riavvio o cambio SIM forzato.

## E03 · Evidenze e limiti

Rilettura diretta positiva. Backup delle 16.21.28 e 16.25.45 cifrati separatamente e verificati con decifratura, SHA-256 e lettura degli archivi. Differenze limitate alle regole e al database statistico. Il file esportato è identico alle due regole originali selezionate. Per annullare la modifica recuperare solo il file dal backup preventivo dopo aver controllato che non ci siano ulteriori modifiche. Si perderebbero gli avvisi SMS.

WAN Starlink cablata, due risposte su due prima e dopo, RMS online e operativo. Due processi OpenVPN invariati, traffico osservato su entrambi nel periodo di lavoro. Allsky con TLS valido, pagina e JPEG HTTP 200, fotogrammi diversi delle 16.22.55 e 16.26.00. Queste verifiche puntuali non certificano la disponibilità continua.

Alle 16.30.43 e 16.40.29 le due regole hanno ancora la stessa impronta, senza modifiche UCI pendenti o ritentativi messaged in cron. Nessun nuovo cambio SIM osservato. Allsky ha pubblicato un nuovo JPEG alle 16.40.58.

Al prossimo cambio reale confrontare evento, singolo SMS ricevuto, assenza di email e contatori. Dopo il prossimo avvio presidiato rileggere subito le regole e ripetere dopo 5 e 15 minuti. Se scompaiono, salvare registro eventi, stato RMS e backup prima di ulteriori interventi. Non ripristinare il vecchio insieme di quattro azioni.
