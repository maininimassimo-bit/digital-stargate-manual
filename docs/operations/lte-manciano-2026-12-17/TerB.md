# Manciano · E01–E03 · Avvisi SMS

18 dicembre 2026, ore CET. Aggiornamento del [verbale ter-A](TerA.md). [Checklist di verifica](Visita-Manciano.md).

## E01 · Ricostruzione

Lo storico RMS colloca l’avvio intorno alle 13.51.56. Nel registro persistente la voce di avvio con causa sconosciuta ha una data incoerente con l’uptime. Alle 13.53.48 compare una modifica esplicita di Events Reporting, coerente con l’orario del file. Il registro non identifica l’autore. L’ultima richiesta di riavvio wget trovata risale al 9 dicembre. I controlli web delle 16.15 e 16.20 hanno avuto successo. Non è giustificato modificare il watchdog. Verificare in sito gli eventi UPS e le operazioni di sincronizzazione RMS al successivo avvio presidiato.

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

Al prossimo cambio reale confrontare evento, singolo SMS ricevuto, assenza di email e contatori. Dopo il prossimo avvio presidiato rileggere subito le regole e ripetere dopo 5 e 15 minuti. Se scompaiono, salvare registro eventi, stato RMS e backup prima di ulteriori interventi. Non ripristinare il vecchio insieme di quattro azioni.
