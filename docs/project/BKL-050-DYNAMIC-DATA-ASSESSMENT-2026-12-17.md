# BKL-050 Q3 — integrità e qualità dei dati dinamici

## Q3-RAW-01 sessioni di luglio

Per ciascuna delle sessioni iniziate il 14, 15 e 16 luglio 2026, sette file RAW hanno impronte diverse da quelle del manifest. Ricostruendo in memoria i terminatori di riga CRLF, tutte le 21 impronte coincidono. Il ricalcolo ha prodotto gli stessi KPI. Gli originali rimangono invariati e la verifica esatta resta aperta.

[Dettagli della verifica](#q3-raw-01-verifica-dei-manifest-di-sessione) e [risultati del ricalcolo](evidence/BKL-050-JULY-REPLAY-2026-12-17.json).

## Ricalcolo Analytics di luglio 2026

Per le tre notti dal 14 al 17 luglio la dashboard del 22 luglio contava 191 pose completate. La [riconciliazione del 18 ottobre](HANDOVER_2026-10-18-CATALOG-NIGHT-RECONCILIATION.md) ha corretto il conteggio dei log cumulativi. Il metodo DSG-MANIFEST-LIGHT-1.0 elimina i duplicati e attribuisce ogni posa in base all'inizio, includendo il limite iniziale della finestra ed escludendo quello finale. Una posa può terminare dopo il limite.

| Notte | Pose prima | Pose dopo | Finestra del manifest | Durata nello storico |
| --- | ---: | ---: | ---: | ---: |
| 14-15 luglio | 48 | 19 | 11 h | 13 h |
| 15-16 luglio | 80 | 32 | 11 h | 13 h |
| 16-17 luglio | 63 | 31 | 13 h | 13 h |

Le 110 partenze escluse e la riduzione di 109 completamenti misurano eventi diversi. Le ore di integrazione sono passate da 31,83 a 13,67. Dividendo per le stesse 39 ore dello storico si passa dall'81,6% al 35,0%. Le 35 ore dei manifest servono ad attribuire le pose. Il ricalcolo dei campioni di guida PHD2 porta la media RMS da 0,79 a 1,16 secondi d'arco.

[Confronto per notte e revisioni Git](evidence/BKL-050-JULY-DASHBOARD-2026-12-20.json) riproducibile con `python .github/scripts/audit-bkl050-july-dashboard.py` in un clone con cronologia completa. Tra le revisioni di ottobre esaminate i manifest e i RAW sono invariati. Le 188 impronte RAW coincidono con la ricevuta di ottobre. Resta separata la verifica dei 207 RAW rispetto ai manifest originali (Q3-RAW-01).

Per le metriche normalizzate coincidono 27 impronte precedenti su 27. Le 27 successive coincidono solo ricostruendo in memoria i terminatori CRLF. Conserviamo le evidenze originali e distinguiamo la ricostruzione dalla corrispondenza esatta dei byte Git.

## Provenienza delle durate nello storico

Il 20 dicembre 2026 abbiamo confrontato tutte le 27 sessioni dello storico con le metriche normalizzate e i manifest. In 20 casi gli estremi coincidono con quelli del sensore di luminosità del cielo (SQM). Il consolidatore cerca anche i campi annidati start ed end. Nelle altre sette sessioni, prive di tali campi, usa le 18 e le 7 del giorno successivo. Il totale di 308,6605 ore comprende quindi anche intervalli convenzionali. Le esposizioni completate sommano 116,1667 ore.

| Mese 2026 | Intervalli SQM | Intervalli convenzionali | Ore nello storico | Ore dei manifest |
| --- | ---: | ---: | ---: | ---: |
| Luglio | 0 | 3 | 39 | 35 |
| Agosto | 1 | 4 | 62,9953 | 54 |
| Settembre | 14 | 0 | 151,7097 | 154 |
| Ottobre | 5 | 0 | 54,9555 | 55 |

In 26 casi su 27 gli intervalli differiscono da quelli di attribuzione delle pose. Le 298 ore dei manifest non sono il denominatore del KPI pubblicato. Il confronto usa il fuso del manifest in assenza di offset e converte gli estremi in UTC. La tolleranza di 0,18 secondi per riga corrisponde a mezza unità dell'ultima cifra delle ore nel CSV.

[Esito del controllo di provenienza](evidence/BKL-050-DURATION-SOURCES-2026-12-20.json) riproducibile con `python .github/scripts/test-bkl050-dashboard-kpis.py` sulla revisione di questo aggiornamento.

## Inventario dei dati dinamici


Verifica preparatoria in isolamento, 17 dicembre 2026, baseline PR #675 candidata. I test sintetici usano sorgenti versionate, fixture e server loopback; non attestano persistenza runtime o continuità del relay reale. Le authority dei consumer restano read-only.

| Consumer | Sorgente | Fallback/identità | Evidenza reperibile |
|---|---|---|---|
| Status | relay v1/observatory-status; snapshot `data/realtime/observatory-status.json` | relay poi fallback, errore esplicito | test-eagle-health-portal-failure-injection, controllo Status browser |
| EAGLE | relay v1/eagle-health; snapshot `data/realtime/eagle-health.json` | fallback distinguibile e UNKNOWN su errore | test-eagle-health-portal-failure-injection |
| Home | roadmap.json, home-session-summary.json (da scientific-session-catalog.json), realtime/latest-observation.json | identità sessione, date separate, aggregati validi, indisponibilità e recupero | test-home-snapshot.cjs PASS |
| Latest observation | realtime/latest-observation.json | coordinate, epoch, zero, dati mancanti/invalidi; refresh | test-latest-observation.cjs PASS |
| Catalogo/Mission Control/Gallery | catalogo sessioni, proiezioni di immagini e transfer | identità sessione e asset, ritiro, errori indipendenti, refresh | test-scientific-session-publication.mjs PASS |
| Dettaglio sessione | catalogo versionato e sessionId | selezione esplicita, determinismo, catalogo vuoto fail-closed | test-scientific-session-detail-routing.mjs PASS |
| Confronto | session-comparison-projection.json | confrontabilità, unità, evidenza e authority | test-session-comparison-read-model.mjs PASS |
| Qualità scientifica | scientific-data-quality-projection.json, scientific-session-catalog.json, scientific-data-quality-f5-validation.json | identità proiezione, stale, evidenza mutata, zero vs indisponibile | test-scientific-data-quality-consumer.mjs PASS |
| Observation Planner | observation-planner-f9-current-night.json | incertezza, dry baseline, policy legacy, authority | test-observation-planner-f9-consumer.mjs PASS |
| Enterprise Search | search/search_index.json, scientific-observation-index.json | contratto pubblico, contenuti escape, path e stato | test-search-center.mjs PASS, controllo statico del contratto |

Esecuzione locale: `node --test .github/scripts/test-search-center.mjs .github/scripts/test-observation-planner-f9-consumer.mjs .github/scripts/test-scientific-data-quality-consumer.mjs .github/scripts/test-scientific-session-detail-routing.mjs .github/scripts/test-session-comparison-read-model.mjs .github/scripts/test-scientific-session-publication.mjs` -> 43/43 PASS. Con Playwright 1.62.1 e Chrome, `node .github/scripts/test-home-snapshot.cjs` e `node .github/scripts/test-latest-observation.cjs` -> PASS. Le prove precedenti sono nel [registro iniziale](BKL-050-AUDIT-BASELINE-2026-12-17.md). Nessuna nuova prova PixInsight, invocazione scientifica, modifica a pipeline o dati sorgente.

Residui Q3: inventario completo di ulteriori servizi e proiezioni, integrità su baseline finale, evidenze autorizzate di persistenza/restart e continuità reale dove applicabili. La verifica del contratto statico Search non equivale a prova end-to-end del ranking o dell'indicizzazione. Ripetere tutti i gate dopo le altre milestone.

## Q3-RAW-01 — verifica dei manifest di sessione

Su 94620b42c, 33 manifest e 207 file RAW tracciati. Nessun RAW privo di riferimento e nessuna cartella di report PDF senza manifest. Esito del confronto esatto **negativo**. [Risultati aggregati](evidence/BKL-050-RAW-INTEGRITY-2026-12-17.json).

| Perimetro | Sessioni | File | Dimensione e SHA-256 esatti | Difformi |
| --- | ---: | ---: | ---: | ---: |
| Con report PDF | 27 | 170 | 149 | 21 |
| Senza report PDF | 6 | 37 | 37 | 0 |

Le sessioni iniziate il 14, 15 e 16 luglio 2026 hanno sette file difformi ciascuna. I file e i manifest sono invariati rispetto ai rispettivi commit iniziali d96150af4, ebc118a05 e a4939d11f. La regola Git che esclude i RAW dalla conversione testuale è stata aggiunta dopo, in daa6d8214. Per tutti i 21 file, ricostruire i terminatori CRLF in memoria riproduce sia la dimensione sia SHA-256 attesi. Il risultato è compatibile con una conversione dei terminatori di riga. Non dimostra quale processo l'abbia eseguita, né un cambiamento dei KPI.

Eseguire dalla radice del checkout `python .github/scripts/audit-bkl050-raw-integrity.py`. Il programma legge HEAD, senza dipendere dai terminatori locali. Sulla baseline indicata emette JSON e termina con codice 1 per le discrepanze. Il controllo automatico in CI esegue soltanto i test sintetici del verificatore. Un loro esito positivo non certifica l'integrità dei dati storici. Ripetere l'audit reale per Q10. Nessun file, hash o riferimento storico è stato corretto automaticamente.

## Q3 — impatto delle discrepanze sui risultati di luglio

Su a300a0b36, eseguire dalla radice pulita `python .github/scripts/audit-bkl050-july-replay.py` con Python 3.13 e fuso Europe/Rome disponibile. Il test estrae dal commit in due directory temporanee il codice di analisi e generazione Markdown, il registro delle configurazioni e gli input di luglio. La prima variante usa i blob Git. Nella seconda solo i 21 file RAW di prova ricevono terminatori CRLF. Dimensione e SHA-256 devono corrispondere ai manifest prima del ricalcolo. Nessuna scrittura sul repository o sui sistemi di acquisizione.

Per ciascuna delle tre sessioni le due elaborazioni producono metriche JSON identiche escluso generated_at e report Markdown identici byte per byte. I report coincidono anche con il testo archiviato normalizzando i terminatori di riga. [Esiti del confronto](evidence/BKL-050-JULY-REPLAY-2026-12-17.json).

Il confronto diretto con le metriche storiche rileva una sola differenza oltre alla data di generazione. Quando SQM è NOT_AVAILABLE il percorso sqm.source_path è nullo nell'analizzatore e valorizzato convenzionalmente nella riconciliazione storica. Stato e qualità rimangono NOT_AVAILABLE. Il confronto controlla esplicitamente questa sola differenza. Il comando `python -B .github/scripts/reconcile-session-night-attribution.py` senza opzioni di scrittura restituisce zero modifiche. Il risultato non dimostra conservazione esatta dei RAW né equivalenza di altri programmi di elaborazione.

## Riepilogo home del 18 dicembre 2026

La build MkDocs genera data/home-session-summary.json dopo la copia del catalogo nel sito. Conserva sessionId, target, lightStarted, lightCompleted, integrationHours, rmsTotalArcsec e severity nello stesso ordine di sessione. Nessuna sostituzione per valori nulli o assenti. Il generatore rifiuta identità mancanti o duplicate. La home conserva la verifica di coerenza con latest-observation e mostra lo stato indisponibile se il riepilogo manca. Servire il sito generato, non la cartella docs. Il confronto test-immersive-latest-consistency.cjs verifica ogni campo e posizione sia in CI sia sulla pubblicazione.

## Q3-LATEST-01 — identità e versione del 18 dicembre 2026

Prima della correzione test-home-snapshot.cjs con versione assente mostrava ancora 2026-10-14_2026-10-15. In test-immersive-status-numbers.cjs con versione 2.0 Stato esponeva 7,00 h, 7 fotogrammi e RMS 7,000″. La vista astronomica controllava già la versione, ma la conversione implicita consentiva un array con un identificativo singolo.

Dopo la correzione i tre componenti richiedono schema_version testuale 1.2 e session_id testuale nel formato AAAA-MM-GG_AAAA-MM-GG. La home continua a richiedere la corrispondenza univoca nel catalogo. Su errore il riepilogo segnala indisponibilità e la vista astronomica non avvia il visualizzatore. Stato mostra trattini per i dati scientifici e conserva i dati meteo. Test sintetici della home e di test-latest-observation.cjs in Chrome, controlli Stato, aggiornamento home e confronto delle 27 sessioni in Chrome, Firefox e WebKit.

## Q3-SKY-01 · Campo visivo e recupero, 18 dicembre 2026

In Chrome con visualizzatore simulato il pannello mostrava −5°, 181° o un trattino mentre la vista usava 1,5°. Dopo un errore nel cambio di livello il ritorno alla sessione precedente lasciava il canvas nascosto. Il pannello ora applica la stessa regola della vista, numero finito maggiore di 0 e fino a 180° inclusi, altrimenti 1,5°. Se la sessione non è disponibile dopo errore HTTP non vengono indicati valori predefiniti per survey e campo. Il ripiego statico ha un proprio campo dichiarato nella nota. Il confronto dopo la pubblicazione verifica anche il campo del pannello. [Prove con dati sintetici](evidence/BKL-050-SKY-RECOVERY-2026-12-18.json).

## Q3-SEARCH-01, 18 dicembre 2026

Confronto isolato del servizio in Chrome, Firefox e WebKit su 11.559 percorsi univoci dell’indice pubblicato dopo #772 e 27 sessioni. Per 4.097 voci cambia la sezione assegnata. Operations passa da 0 a 290 risultati, Developer da 0 a 107 e Manuale tecnico da 0 a 893. SHA-256 invariati per ID, collegamenti, titoli e testi ordinati per ID e per la risposta integrale alla query type:scientific-session. Il punteggio dei documenti può cambiare per effetto della sezione. Verificati in Chrome i tre filtri nella pagina pubblica con script candidati. Il pannello esplicita il conteggio mostrato, fino a 50 risultati. [Confronto per motore](evidence/BKL-050-SEARCH-SECTIONS-2026-12-18.json).

## Q3-SEARCH-03, 18 dicembre 2026

Chrome, ricerca Operations a pagina 2, cambio immediato in Developer. Prima, il JSON dichiarava Developer ma conteneva 50 voci Operations e il CSV iniziava con Operations. Con lo script candidato sulla pagina pubblica non viene creato alcun file durante l’attesa. A ricerca conclusa il JSON mostra pagina 1 e 50 voci Developer, confermate dalla prima riga CSV. Prova isolata su Chrome, Firefox e WebKit con 101 voci e filtro finale univoco. Controllati i dati in memoria prima del salvataggio, lo stato dei tre comandi e aria-busy. [Evidenza](evidence/BKL-050-SEARCH-EXPORTS-2026-12-18.json).

## Q3-INDOOR-01, 19 dicembre 2026

La validazione 50404575208 ha registrato un timeout sul ritorno allo stato corrente. In Chrome locale con fornitori bloccati, aggiungendo 150 ms alle risposte simulate dopo la prima, il test precedente ha superato una sequenza senza inviare il campione non valido. Non è provata la causa del timeout remoto. Il test corretto attende le scritture dell’attributo di stato e conta le richieste. In tre prove con ritardo e tre senza, osservate cinque richieste per prova, corrente, scaduta, umidità 101%, errore di rete e recupero. Nessun accesso al sensore reale.

## Q3-QUALITY-01, 19 dicembre 2026

PR #786 integrata e verificata su Pages. Q3 e Q8. Qualità complessiva assente o non riconosciuta in Observatory Status. Stati osservati e punteggio EAGLE ora indisponibili in entrambi i casi sintetici su tre motori. Q10 aperta. Riprodotto su Pages in Chrome con risposte intercettate e scadenza futura. Prima della correzione cupola OPEN, stato osservato SAFE e punteggio 100/100. Dopo la correzione UNKNOWN, UNKNOWN e UNAVAILABLE. La prova ripristina dati validi tra i casi e controlla che DEGRADED resti ammesso per la proiezione osservatorio. In Chrome con script candidato, sospendere le letture, spostare Date.now avanti di 120 secondi con scadenza a 90, aprire il primo capitolo e tornare indietro. Ripristino confermato da pageshow.persisted, stati scaduti e nessuna nuova lettura. [Evidenza sintetica](evidence/BKL-050-STATUS-QUALITY-2026-12-19.json). Nessuna misura sul relay reale.

## Q3-ORDER-01, 19 dicembre 2026

PR #787 integrata e verificata su Pages. Q3 e Q8. Observatory Status scarta scadenze non valide e risposte superate da un aggiornamento successivo. Prove sintetiche su tre motori. Q10 aperta. In Chrome su Pages con risposte simulate, un ciclo precedente rilasciato dopo CLOSED, UNSAFE e 50/100 ripristinava OPEN, SAFE e 100/100. Il test test-immersive-status-expiry.cjs ritarda la lettura JSON del relay e poi del fallback in due prove distinte. Dopo la correzione resta il risultato successivo. Sono respinti 31 febbraio, data senza fuso, valore numerico e 29 febbraio di anno comune nel singolo segnale. Recupero verificato con il 29 febbraio 2028 e offset esplicito. [Evidenza](evidence/BKL-050-STATUS-ORDER-2026-12-19.json). Nessun accesso al relay reale.

## Q3-ORDER-02, 19 dicembre 2026

PR #788 integrata e verificata su Pages. Q3 e Q8. Controllo dell’orario aggregato di osservatorio ed EAGLE per pagina e canale. Recupero e indipendenza verificati su tre motori con dati simulati. Q10 aperta. In Chrome su Pages una nuova richiesta con osservazione arretrata di 30 secondi riportava OPEN, SAFE e 100/100 dopo CLOSED, UNSAFE e 50/100. Riprodotti anche orario assente, 31 febbraio e istante futuro. Il test test-immersive-status-expiry.cjs verifica indisponibilità e recupero dopo ogni caso e alterna avanzamenti indipendenti. Un primo tentativo cambiava il nome del trasporto e attivava il percorso archivio. Il controllo finale conserva CLOUD RUN e verifica UNKNOWN_QUALITY. [Evidenza](evidence/BKL-050-OBSERVATION-TIME-2026-12-19.json). Nessuna misura sul relay reale.

## Q3-ORDER-03, 19 dicembre 2026

PR #789 integrata e verificata su Pages. Q3 e Q8. Orari dei singoli segnali verificati separatamente. Prove simulate di cupola, CPU, temperatura indipendente e recupero su tre motori. Q10 aperta. In Chrome su Pages, mantenendo valido l’orario aggregato, cupola e CPU con istante arretrato di 30 secondi, assente, impossibile o futuro producevano OPEN, CPU visibile e 100/100. Il test test-immersive-status-expiry.cjs verifica dopo ogni caso la rimozione dei dettagli, lo stato della cupola, gli strumenti, la temperatura valida, il punteggio indisponibile per segnale richiesto e il recupero. [Evidenza](evidence/BKL-050-SIGNAL-TIME-2026-12-19.json). Nessuna misura sul relay reale.

## Q3-EAGLE-01, 19 dicembre 2026

PR #790 integrata e verificata su Pages. Q3 e Q8. Escluso il punteggio EAGLE incoerente in sette casi simulati su tre motori. Verificati recupero e zero reale. Q10 aperta. In Chrome su Pages la CPU nulla, il rapporto di memoria 1,1, il tempo di attività negativo, il volume D assente o duplicato, il volume C al 19% e la sincronizzazione futura lasciavano 100/100. Il test test-immersive-status-expiry.cjs verifica punteggio, conteggio, riepilogo, strumenti e recupero dopo ogni caso. Ammessi spazio libero al 20% e zero numerico con esito degradato. Confrontati policy BKL-036 F5, Invoke-EagleHealthPolicy.ps1 ed Export-EagleHealthPortalProjection.ps1. La proiezione pubblica non include le serie necessarie per ricalcolare le finestre. [Evidenza](evidence/BKL-050-EAGLE-MEASURES-2026-12-19.json). Nessun accesso al relay reale.

## Q3-EAGLE-02, 19 dicembre 2026

PR #791 integrata e verificata su Pages. Q3 e Q8. Esportazione EAGLE offline verificata su PowerShell 5.1 e 7.6.9 in 14 scenari per versione. Distribuzione sul sistema sorgente e Q10 aperte. Il test .github/scripts/test-eagle-health-portal-projection.ps1 esegue esportatore e valutatore effettivi su file temporanei sintetici. Prima della modifica, nel fuso di Roma, PowerShell 7.6.9 restituiva REQUIRED_SIGNAL_NOT_CURRENT in tutti i casi, compresi quelli validi. Windows PowerShell accettava percentuali CPU e memoria negative o superiori a 100, spazio libero al 101% e D duplicato. Dopo la modifica gli stati, i punteggi e le motivazioni coincidono. Verificati orari UTC e assenza delle due serie private. [Evidenza](evidence/BKL-050-EAGLE-WINDOW-2026-12-19.json). Nessun avvio di raccolta o pubblicazione sul relay. Cinque valori sintetici non dimostrano la cadenza reale.

## Q3-EAGLE-03, 19 dicembre 2026

PR #792 integrata e verificata su Pages. Q3 e Q8. Finestra EAGLE a coppie temporizzate, nove casi simulati su PowerShell 5.1 e 7.6.9. Distribuzione e Q10 aperte. In test-eagle-host-health-collector.ps1 le sonde sono sostituite e WindowPath è isolato anche per le prove preesistenti. Il test inizializza serie sintetiche, verifica entrambi gli array della proiezione, il numero di coppie e il recupero. Nessuna scrittura della finestra da classi lente o esecuzioni concorrenti escluse. Verificata anche la suite di esportazione Q3-EAGLE-02. [Evidenza](evidence/BKL-050-EAGLE-CADENCE-2026-12-19.json). La cadenza reale non è misurata. Dopo migrazione servono cinque nuove coppie valide.

## Q3-EAGLE-04, 19 dicembre 2026

PR #793 integrata e verificata su Pages. Q3 e Q8. Guasti simulati delle cinque sonde EAGLE, 17 passaggi dal raccoglitore alla proiezione per versione PowerShell. Distribuzione e Q10 aperte. In test-eagle-health-portal-projection.ps1 tutte le sonde sono simulate su file temporanei. Prima della modifica i cinque guasti provocavano eccezioni in entrambe le versioni. Ora ogni proiezione ha il nuovo identificativo di correlazione e conserva le altre misure. Verificati assenza della diagnostica privata, punteggio nullo e ripresa. Per CPU e memoria la prima lettura dopo il guasto restituisce WINDOW_NOT_COMPUTABLE. Per la ripresa completa si reinseriscono quattro coppie temporizzate sintetiche prima della quinta lettura. [Evidenza](evidence/BKL-050-EAGLE-PROBES-2026-12-19.json). Nessun accesso al relay.

## Q3-EAGLE-05, 19 dicembre 2026

PR #794 integrata e verificata su Pages. Q3 e Q8. Validazione offline prima della pubblicazione EAGLE, 17 proiezioni e sei casi temporali per versione PowerShell. Distribuzione e Q10 aperte. In test-eagle-health-portal-projection.ps1 si verifica la ricevuta con lo stesso identificativo della raccolta simulata. Prima della correzione in Europa/Roma PowerShell 7.6.9 respingeva come scadute tutte le 17 proiezioni. Entrambe le versioni accettavano orari futuri e senza fuso. Dopo la correzione passa anche lo scostamento UTC meno cinque ore. Respinti orario futuro, scadenza passata, intervallo invertito, fuso mancante e data impossibile con controllo della motivazione. [Evidenza](evidence/BKL-050-EAGLE-PUBLISH-TIME-2026-12-19.json). Nessun accesso al relay o alle credenziali operative.

## Q3-RETRY-01, 19 dicembre 2026

PR #795 integrata e verificata su Pages. Q3 e Q8. Limiti e scadenza dei tentativi di pubblicazione EAGLE e Observatory Status verificati offline in 32 prove. Distribuzione e Q10 aperte. Lo script test-bkl050-telemetry-retries.ps1 sostituisce Invoke-WebRequest e Start-Sleep localmente. Prima della modifica EAGLE effettuava due tentativi con limite zero e quattro con limite due. Su Windows PowerShell anche Observatory Status riproduceva il problema. Su PowerShell 7 il secondo canale scartava i dati validi per perdita del fuso. Dopo la modifica verificati successo immediato, limiti zero e due, errore permanente, recupero da 408 e 429, timeout, scadenza durante attesa e osservazione futura. [Evidenza](evidence/BKL-050-TELEMETRY-RETRIES-2026-12-19.json). Nessun invio al relay o impiego di credenziali reali.

## Q3-RECEIPT-01, 19 dicembre 2026

PR #796 integrata e verificata su Pages. Q3 e Q8. Ricevute di pubblicazione verificate con 68 casi simulati e 12 prove HTTP locali. Distribuzione e Q10 aperte. Prima della correzione test-bkl050-telemetry-retries.ps1 rilevava 17 false conferme per versione, inclusi HTML e identificativi errati. Confrontati infrastructure/telemetry-relay/app.py e Start-ObservatoryStatusTelemetryRelay.ps1. Eseguire anche `python .github/scripts/test-bkl050-telemetry-loopback.py` dalla radice su Windows con i due interpreti. Il server temporaneo su 127.0.0.1 verifica la chiave e il numero di richieste. [Evidenza](evidence/BKL-050-TELEMETRY-RECEIPTS-2026-12-19.json). Nessun accesso all’istanza operativa. Una ricevuta non dimostra la successiva lettura del dato.

## Q3-RECEIPT-02, 19 dicembre 2026

PR #797 integrata e verificata su Pages. Q3 e Q8. Dodici invii e riletture locali con il relay del repository, verifica di isolamento e scadenza. Distribuzione e Q10 aperte. Eseguire `python .github/scripts/test-bkl050-relay-readback.py` dalla radice. Il test istanzia Handler di infrastructure/telemetry-relay/app.py solo su loopback, con sorgente sintetica. Su Windows verifica due interpreti, in CI Linux usa pwsh. Prima della modifica entrambe le richieste Unicode in 5.1 restituivano 422. Ora ASCII, UTF-8 e UTF-8 con BOM producono 202 e rilettura identica ai byte del JSON senza BOM. Verificati no-store, canali indipendenti, contatori, identificativi e 404 su file temporanei resi scaduti. [Evidenza](evidence/BKL-050-RELAY-READBACK-2026-12-19.json). Nessun accesso all’istanza operativa.

## Q3-RECEIPT-03, 19 dicembre 2026

PR #798 integrata e verificata su Pages. Q3 e Q8. Il relay locale conserva il campione più recente anche con invii concorrenti. Restano aperte la verifica in ambiente operativo e Q10. Eseguire `python .github/scripts/test-bkl050-relay-readback.py` dalla radice. Prima della correzione entrambi i canali accettavano con 202 un campione arretrato di 30 secondi ancora valido. Ora restituiscono 409 e conservano i dati più recenti anche con fuso +02:00. Provati replay, quattro invii concorrenti, orari futuri e senza fuso. In Chrome la pagina pubblicata con letture intercettate su loopback mantiene UNSAFE dopo il vecchio SAFE. Nessun comando né accesso al relay operativo. [Evidenza](evidence/BKL-050-RELAY-ORDER-2026-12-19.json).

## Q3-RECEIPT-04, 19 dicembre 2026

PR #799 integrata e verificata su Pages. Q3 e Q8. Il relay locale distingue i reinvii identici dai conflitti sul campione corrente. Verifica operativa e Q10 aperte. Eseguire `python .github/scripts/test-bkl050-relay-readback.py` dalla radice. Prima, due invii discordanti allo stesso istante con chiave uguale o diversa sostituivano il dato su entrambi i canali. Ora il relay restituisce 409 anche a parità di istante con offset diverso e per un nuovo istante con la chiave corrente. Fra quattro richieste simultanee discordanti una sola riceve 202. Il reinvio identico mantiene ricevuta e data di modifica del file. Chrome su Pages con letture intercettate su loopback mantiene UNSAFE dopo il SAFE discordante. Nessuna modifica alla Safety Authority. [Evidenza](evidence/BKL-050-RELAY-CONFLICT-2026-12-19.json).

## Q3-ROADMAP-02, 19 dicembre 2026

PR #806 integrata e verificata su Pages. Q3 e Q8. La testata segue il pacchetto aggiornato dalla home. Rifiutati identificativi incoerenti e percentuali fuori intervallo. Q10 aperta. Prima, simulando BKL-046 al posto di BKL-051, la testata conservava BKL-051. Anche un codice assente e il 137% producevano un riepilogo pronto. Ora aggiornamento manuale, indisponibilità e recupero aggiornano la testata in base alla risposta roadmap. La validità delle fonti scientifiche resta distinta.

Servire la build su loopback, impostare DSG_TEST_BASE_URL con slash finale e DSG_ENGINE a chromium, firefox o webkit. Eseguire `node .github/scripts/test-bkl050-roadmap-reads.cjs`. Una sola lettura iniziale per pagina. Sulla home sette anomalie seguite ciascuna da recupero, più una risposta iniziale tardiva simulata nel lettore. Verificato anche il rifiuto del pacchetto assente in Documentazione, Architettura e Roadmap. Il test modifica soltanto risposte locali. [Evidenza](evidence/BKL-050-ROADMAP-SNAPSHOT-2026-12-19.json).

Q8, PR #808. Il workflow 50474601601 è scaduto in attesa di due risposte ritardate. Il test poteva riconoscere valori residui del ciclo precedente. Ora attende due marcatori distinti del ciclo preparatorio prima di simulare il ritardo. In locale la suite di scadenza è passata tre volte su Chrome, una su Firefox e una su WebKit sia prima sia dopo la modifica. Il timeout CI non è stato riprodotto localmente. Nessuna modifica al runtime di telemetria.

## Q3-ROADMAP-03, 19 dicembre 2026

PR #808 integrata e verificata su Pages. Q3 e Q8. Il riepilogo della roadmap viene confrontato con gli stati delle singole voci. Q10 aperta. In Chrome il riepilogo precedente accettava il 99% con 45 elementi completati su 50, lo scambio di una voce attiva con una pianificata nei conteggi e uno stato sconosciuto. La versione candidata rifiuta i tre casi e conserva il 90% della risposta valida.

Eseguire `node .github/scripts/test-bkl050-roadmap-reads.cjs` per motore come in Q3-ROADMAP-02. Tredici anomalie e tredici ripristini per motore sulla home. Architettura, Documentazione e Roadmap rifiutano anche una percentuale numerica ma errata. In Chrome `node .github/scripts/test-immersive-compact-layout.cjs` verifica che un riepilogo tutto a zero con schede presenti non mostri un indicatore. Con tre schede coerenti e da zero a tre completate verifica 0%, 33%, 67% e 100%, compresa la larghezza nulla dei segmenti senza voci. [Evidenza](evidence/BKL-050-ROADMAP-COUNTS-2026-12-19.json). Nessuna modifica alle decisioni di avanzamento delle milestone.


## Q3-99, 19 dicembre 2026

PR #831 integrata e verificata su Pages. Q3 e Q8. Riconciliati 21 indicatori su 27 sessioni e 696 immagini. Un frame iniziato prima del termine e salvato dopo spiega lo scarto di 600 s. Q10 aperta.

Eseguire `python .github/scripts/test-bkl050-dashboard-kpis.py site/analytics/dashboard/index.html` dopo la build Pages. Senza argomento lo script controlla il Markdown della dashboard. Richiede Python 3.13 con dati IANA delle zone orarie. [Esito e versione dei CSV](evidence/BKL-050-DASHBOARD-KPIS-2026-12-19.json).

Il controllo ricalcola i valori senza importare il generatore. Verifica gruppi per sessione, target e filtro, conteggi per configurazione, finestre dei salvataggi e identificativo della versione. Le medie RMS e completamento usano rispettivamente 23 e 22 sessioni con valori disponibili. I due controlli negativi alterano in memoria il conteggio delle sessioni e la versione.

Il registro riporta 697 frame completati e 116,2 ore visualizzate. Il catalogo conta 696 immagini e 116 ore. Il 13-14 ottobre si registrano 56 frame contro 55 immagini. Nel log NINA di quella sessione le righe 2197, 2198 e 2210 collocano in ordine avvio, fine e salvataggio della posa 0055. In ora italiana la finestra termina alle 05:59:50, tra avvio alle 05:58:37 e fine alle 06:08:37. Il salvataggio alle 06:08:54 resta fuori finestra. Le ore di sessione sono arrotondate a quattro decimali. Il test richiede un riesame se cambia il quadro degli scarti.

La riconciliazione copre i dati del repository e la loro presentazione. Restano separati la verifica dei RAW, verifica degli strumenti e accettazione finale.


## Q3-100, 19 dicembre 2026

PR #833 integrata e verificata su Pages. Q3, Q5 e Q8. La dashboard mostra le sessioni con dati per completamento e RMS e spiega la finestra dei salvataggi. Valori invariati. Q10 aperta.

Il controllo esteso falliva sul completamento della versione precedente. Ora il generatore conta anche lo zero e scarta i campi assenti. Su 27 sessioni, 22 contribuiscono al completamento e 23 alla media RMS. I 21 valori, le tre tabelle, il grafico, la versione e la data delle fonti sono invariati. Per le immagini conta il momento del salvataggio. Il caso del 14 ottobre resta documentato in Q3-99. [Prove](evidence/BKL-050-DASHBOARD-CONTEXT-2026-12-19.json).


## Q3-101, 19 dicembre 2026

PR #834 integrata e verificata su Pages. Q3, Q5 e Q8. Le schede mensili espongono ore e sessioni per mese e una percentuale leggibile. Riconciliati quattro mesi con i CSV. Q10 aperta. Il test raggruppa le sessioni per mese di inizio come registrato nei CSV e verifica ordine, conteggio, ore e rapporto fra integrazione e durata. Il browser mantiene la vista precedente se mancano una scheda, il conteggio o il testo delle ore.


## Q9-102, 19 dicembre 2026

PR #835 integrata e verificata su Pages. Q8 e Q9. Analytics Center evita una seconda pubblicazione su push quando le viste sono allineate. Conservati invio dopo un nuovo commit e avvio manuale. Q10 aperta.

Su #835 Analytics Center Sync 50538224049 segnalava viste allineate ma avviava il deploy 50538271937. La pubblicazione 50538224306 era annullata e il controllo 50538282567 saltato. Il confronto manuale 50539448852 sullo stesso commit ha avuto successo. Si tratta di una lacuna nella verifica automatica, senza evidenza di perdita di dati.

Il test `python .github/scripts/test-bkl050-analytics-dispatch.py` verifica la condizione e la relazione fra workflow. Prova separata della fase Bash con Git simulato in directory temporanea. Nessuna scrittura remota durante la simulazione. Dopo il merge verificare che la sincronizzazione senza variazioni salti il secondo deploy e che il confronto riesca sul commit pubblicato. [Evidenza](evidence/BKL-050-ANALYTICS-DISPATCH-2026-12-19.json).


## Q3-103, 19 dicembre 2026

PR #836 integrata e verificata su Pages. Q3 e Q8. Controllo di regressione sui 207 RAW storici e sui nuovi ingressi. Restano 21 file difformi rispetto ai manifest. Q3-RAW-01 e Q10 aperti.

Su 6457f60b5 il comando `python .github/scripts/audit-bkl050-raw-integrity.py` restituisce ancora codice 1. I 186 riscontri esatti e i 21 scarti riproducibili con CRLF restano invariati. La ricostruzione in memoria ha consentito di calcolare con git hash-object senza scrittura 15 identificativi distinti, previa verifica di dimensione e SHA-256. Nessuno disponibile tramite git cat-file nel checkout o HEAD sulla risorsa GitHub Git blobs del repository. Risposte 404 per i 15 candidati e 200 per il controllo positivo. La ricerca diretta non esclude copie esterne.

Il comando separato `python .github/scripts/audit-bkl050-raw-integrity.py --regression` verifica il mantenimento delle impronte storiche di percorso, SHA-256 dei byte Git, dimensione e SHA-256 dichiarati nel manifest. Le impronte ordinate sono in `.github/scripts/bkl050-raw-baseline.json`. La CI segnala il debito esistente e fallisce anche per sostituzioni a conteggio invariato, rimozioni, aggiunte difformi o non elencate. Una rettifica autorizzata dei dati storici richiede revisione della baseline. La verifica esatta dei byte resta obbligatoria per il collaudo Q10. [Evidenza](evidence/BKL-050-RAW-REGRESSION-2026-12-19.json).


## Q3-104, 19 dicembre 2026

PR #837 integrata e verificata su Pages. Q3 e Q8. Due checkout storici condividono lo stesso archivio Git. Entrambi contengono 21 copie su 21 conformi ai manifest su disco. Provenienza indipendente non dimostrata. Q3-RAW-01 e Q10 aperti.

Eseguire con Python 3.13 dalla radice del repository `python .github/scripts/audit-bkl050-july-candidates.py PERCORSO_CHECKOUT` indicando una copia locale autorizzata. Il comando legge i manifest e i blob tracciati da HEAD. Sui file candidati controlla dimensione e SHA-256 prima di confrontare i byte normalizzati in memoria con i blob storici. Si interrompe se cambia il perimetro di luglio. Il codice 0 indica corrispondenza dei soli candidati, senza certificare la provenienza. Per il confronto rigoroso resta valido il comando Q3-103 senza opzioni.

Per ciascuna delle tre notti iniziate il 14, 15 e 16 luglio sono conformi sette file in ciascun checkout. Verifiche separate con git ls-files --eol e git rev-parse mostrano 21 blob di indice identici a quelli di main, con LF in indice e CRLF su disco. Entrambi i checkout hanno core.autocrlf attivo e attributo text=auto. Il repository corrente usa -text e restituisce 0 su 21 nel controllo negativo. Le copie sono compatibili con la conversione automatica e non costituiscono due fonti indipendenti. Nessuna modifica alle sessioni o ai manifest. [Evidenza aggregata](evidence/BKL-050-RAW-CANDIDATES-2026-12-19.json).


## Q3-105, 19 dicembre 2026

PR #838 integrata e verificata su Pages. Q3 e Q8. Prova di recupero in repository temporaneo con 207 riscontri su 207 e rollback esatto. Su HEAD restano 21 scarti. Q3-RAW-01 e Q10 aperti.

Eseguire `python .github/scripts/rehearse-bkl050-july-recovery.py PERCORSO_CHECKOUT` con Python 3.13, Git e una copia autorizzata. La prova crea un repository bare temporaneo e legge gli oggetti sorgente tramite alternates. Scrive solo oggetti e indice temporanei, senza commit o riferimenti remoti. Verifica le 21 sostituzioni, ripete il confronto dei manifest su tutto il patrimonio e ricrea l'albero Git di partenza. Le due copie correlate hanno prodotto lo stesso esito. Il test CI `python .github/scripts/test-bkl050-july-recovery.py` usa file derivati, verifica anche il rifiuto di un file alterato e confronta l'indice sorgente.

Il controllo storico fallisce nella simulazione per le 21 impronte diverse, come previsto. Il confronto esatto fallisce sul repository reale. Il ricalcolo separato `python .github/scripts/audit-bkl050-july-replay.py` conferma su tre sessioni equivalenza delle metriche escluso generated_at e uguaglianza dei report Markdown fra varianti. Resta la distinzione documentata per sqm.source_path nelle metriche archiviate. [Evidenza](evidence/BKL-050-RAW-REHEARSAL-2026-12-19.json).

L'architettura Analytics prevede RAW immutabili. In assenza di una decisione esplicita, mantenere invariati RAW e baseline. Per un eventuale intervento separato conservare i manifest e la cronologia, verificare che cambino solo i terminatori dei 21 file, riesaminare la baseline e i controlli legati alle discrepanze, ripetere audit esatto, regressione, ricalcolo, ARB e RQ. Il successo della simulazione non dimostra origine indipendente.


## Avviso nei report HTML, incremento 127

Su 43d2fb925 il confronto esatto ha confermato 21 differenze di impronta su 207 file. Difetto di comunicazione in accesso diretto. L'indice segnalava il problema, i tre report delle sessioni iniziate il 14, 15 e 16 luglio riportavano solo la conservazione dei log. La build inserisce una nota distinta dal contenuto storico, collegata al riepilogo iniziale. Nessuna modifica a RAW, manifest, KPI, PDF, Markdown di sessione o baseline.

Il nuovo controllo fallisce sulla build precedente. Sulla candidata verifica la nota solo in tre report su 27, il collegamento e il testo originale di 2197 blocchi. A 320 px senza script la pagina Q3 occupava 502 px. Ora rientra nella finestra. Il riepilogo precede le tabelle per evitare spostamenti della destinazione durante il caricamento.

Dopo la build strict eseguire python .github/scripts/test-bkl050-report-html.py --site site e node .github/scripts/test-bkl050-report-integrity.cjs con DSG_TEST_BASE_URL e DSG_ENGINE del workflow immersivo. Diciotto percorsi locali con tre motori, tre report, JavaScript attivo o disattivo. Focus sul link e Invio, controllo del titolo raggiunto. [Evidenza](evidence/BKL-050-SESSION-INTEGRITY-NOTE-2026-12-20.json). Q3-RAW-01 resta aperto.


## Dashboard storica e vista corrente, incremento 131

La versione statica generata il 22 luglio 2026 alle 11:41 UTC riporta tre sessioni di luglio, 31,8 ore di integrazione, efficienza 81,6% e RMS medio 0,79 arcsec. Alla revisione a3a46237d la [dashboard corrente](../analytics/dashboard.md) riporta per lo stesso mese tre sessioni, 13,67 ore, 35,0% e 1,16 arcsec. Il numero di sessioni non stabilisce equivalenza di dati o metodo. Per le letture operative usare la vista corrente.

Il titolo e la testata della versione storica ora indicano archivio e data. Confrontati con la revisione iniziale 24 blocchi di valori KPI, tabelle, SVG e footer, invariati a parita di terminatori di riga. Eseguire python .github/scripts/test-bkl050-dashboard-kpis.py per verificare separatamente i dati consolidati. [Esiti](evidence/BKL-050-ANALYTICS-ARCHIVE-2026-12-20.json).


## Coerenza delle percentuali al rinnovo della dashboard

Sul sito locale prima della correzione Chrome accettava un aggiornamento con 99,9% per le tecnologie assistive e 35,0% a video. Ora la dashboard verifica nome, scala 0-100, valore numerico, testo visibile, alternativa e percentuale accessibile. Lo scarto ammesso per arrotondamento arriva a 0,05 punti percentuali. Verifica anche la presenza della nota sulla durata. In caso di errore mantiene i dati precedenti e avvisa il lettore.

[Prove di aggiornamento](evidence/BKL-050-EFFICIENCY-REFRESH-2026-12-20.json) con risposte simulate su Chrome, Firefox e WebKit. Il controllo nel browser confronta le rappresentazioni dello stesso dato. Il riscontro con le fonti CSV resta affidato al test indipendente dei KPI.


## Chat in sola lettura e risposte tardive

Q3-CHAT-01, severità Minor. La pagina mantiene una sola richiesta in corso e distingue una risposta alla domanda precedente dalla bozza corrente. Un errore di credenziale scaduta richiede un nuovo accesso. Quando cambia la credenziale la vista elimina la risposta precedente e ignora i risultati in ritardo della richiesta precedente. Nessuna variazione al gateway o alle autorizzazioni. [Prove simulate](evidence/BKL-050-CHAT-FEEDBACK-2026-12-20.json).


## Revisione fotografica e cambio di caricamento

Q3-PHOTO-01. In Chrome una risposta simulata 409 alla seconda apertura lasciava visibile la prima revisione. Il client ora rimuove i dettagli precedenti e revoca il relativo URL locale prima della nuova richiesta. La vista compare solo dopo il caricamento dei dati e dell'eventuale anteprima. I test sintetici non dimostrano che vi sia stata una pubblicazione errata in esercizio. [Risultati](evidence/BKL-050-PHOTO-REVIEW-2026-12-20.json).


## Conflitto di revisione fotografica

BKL-050, incremento 145 del 20 dicembre 2026. Chrome lasciava attiva la pubblicazione dopo il rifiuto simulato. Ora REVIEW_CHANGED su salvataggio privato o pubblicazione e PUBLICATION_NOT_ALLOWED invalidano anteprima, selezione e conferma. Nessuna prova di pubblicazione errata in esercizio. [Prove sintetiche](evidence/BKL-050-PHOTO-CONFLICT-2026-12-20.json).


## Accesso negato al modulo fotografico

BKL-050, incremento 146 del 20 dicembre 2026. Prima della correzione Chrome mostrava ancora due record, revisione, titolo e file selezionato dopo un 403 simulato. Ora il modulo si blocca e rimuove i dati dalla vista. Nel test HTTP locale un secondo accesso valido recupera titolo e sessione dal servizio anche dopo la rimozione della sessione dal catalogo. File diverso respinto e blocco ricevuto una sola volta. [Prove sintetiche](evidence/BKL-050-PHOTO-SESSION-2026-12-20.json).


## Scadenza della sessione fotografica

BKL-050, incremento 147 del 20 dicembre 2026. Prima della modifica il solo avanzamento del tempo lasciava visibili due record e una revisione confermata. Con orologio ed eventi simulati il timer, pageshow e visibilitychange bloccano il modulo e svuotano la vista. Una risposta tardiva non ripristina i dati. Un invio già partito potrebbe aver avuto effetto sul servizio. Verificare lo stato in archivio dopo il nuovo accesso. [Prove sintetiche](evidence/BKL-050-PHOTO-EXPIRY-2026-12-20.json).


## Rinnovo durante il trasferimento

BKL-050, incremento 148 del 20 dicembre 2026. Chrome e servizio HTTP locale. Dopo la ricezione del secondo blocco del file originale la prova ritarda la risposta e simula la scadenza. Prima il nuovo accesso veniva ignorato. Ora il modulo recupera la bozza senza inviare altri blocchi o creare un nuovo caricamento. Dopo la riselezione dei file completa la revisione e il salvataggio privato. Entrambi i blocchi originali ricevuti una sola volta. [Prove sintetiche](evidence/BKL-050-PHOTO-TRANSFER-2026-12-20.json).


## Risposte delle risorse JSON

Incremento 151. Eseguire node .github/scripts/test-bkl050-observe-feeds.cjs con Playwright per cinque scenari HTTP locali. Verificati successo, 503 sul riepilogo, errori combinati, redirect respinto e disconnessione. Il controllo test-immersive-latest-consistency.cjs registra gli esiti BKL050_JSON_GET prima del confronto dei contenuti. Lo stato ok indica HTTP 200 e un oggetto JSON leggibile. I controlli successivi confrontano i campi delle sessioni e la vista. Sul portale le tre risorse hanno risposto 200 e il riepilogo ha superato il confronto su 27 sessioni. [Analisi storica](BKL-050-SECURITY-ASSESSMENT-2026-12-17.md#risposte-delle-risorse-json).


## Guasti isolati nel riepilogo della home

Q3-HOME-503. In Chrome un 503 simulato sul riepilogo delle sessioni eliminava anche la roadmap valida. Ora la scheda del programma e la coppia scientifica si aggiornano separatamente. Se manca il riepilogo o l'ultima osservazione, il portale rimuove sessione, misure, date e totali dal riepilogo e propone il catalogo. Se manca la roadmap, conserva i dati scientifici verificati e rimuove package e data del programma.

Il riepilogo complessivo resta unavailable fino al recupero di tutte le fonti. Il messaggio identifica la sezione interessata e propone Aggiorna riepilogo. Nove prove HTTP 503 simulate, con recupero manuale e senza download del catalogo completo su Chrome, Firefox e WebKit. Controllati anche contatori, pausa e letture condivise della roadmap. [Esiti](evidence/BKL-050-HOME-ISOLATION-2026-12-21.json).


## Date degli identificativi di sessione

Q3-SESSION-01. In Chrome il riepilogo accettava nove identificativi sintetici non validi su una registrazione diversa dalla più recente. La pagina di stato mostrava anche le misure associate al 29 febbraio 2026. Non sono emersi identificativi errati nelle 27 sessioni pubblicate.

Il controllo condiviso verifica formato, esistenza di entrambe le date in UTC e ordine cronologico. Nel riepilogo si applica a tutte le righe prima dei totali e mantiene i controlli di unicità e corrispondenza. Le prove includono il 29 febbraio 2024 e il passaggio di anno. Le date impossibili e invertite vengono respinte anche nella vista astronomica e nello stato su Chrome, Firefox e WebKit. Il meteo resta indipendente. [Prove](evidence/BKL-050-SESSION-DATES-2026-12-21.json).


## Intestazioni dei target dopo aggiornamento

La dashboard accettava uno snapshot senza associazioni esplicite per la posizione in classifica. Difetto di accessibilità di severità media. Prima della sostituzione si verificano gli identificativi univoci nel nuovo pannello e i riferimenti di ogni cella alla colonna e al target. Sei casi negativi in test-immersive-executive-dashboard.cjs coprono riferimenti assenti, errati e duplicati. Restano visibili i dati precedenti con avviso e si conservano filtro e focus. Verificati anche dati validi, tabella vuota e ripresa.

[Esiti locali con risposte simulate](evidence/BKL-050-DASHBOARD-HEADERS-2026-12-21.json). Chrome e Firefox hanno superato la prova. WebKit ha segnalato un errore di ridimensionamento al caricamento prima della correzione CSS. Due esecuzioni complete successive sono riuscite.


## Q3-WX-01, temperature CloudWatcher

Major, 21 dicembre 2026. Il JSON pubblico di 283 notti coincideva con il generatore su 75ec26406. Due massime di 999 gradi rendevano inattendibile lo storico meteo. [Confronto dei riepiloghi](evidence/BKL-050-CLOUDWATCHER-2026-12-21.json).

| Notte iniziale 2026 | Riscontro | Intervento |
| --- | --- | --- |
| 14 agosto | 18 righe Unknown con zero e 16 con 999 | Estremi da 0 e 999 a 26,3 e 36,8 gradi. Vento medio da 3,7 a 3,8 |
| 7 settembre | 17 righe Unknown con zero | Minima da 0 a 21,1 gradi |
| 15 dicembre | Massima 999 nel solo aggregato | Esclusa dal catalogo fino a disponibilità di una fonte valida |

Su 282 riepiloghi risultanti, 280 invariati. Durate e pioggia invariate nelle due notti ricalcolate. Il generatore usa campioni classificati per temperatura, umidità e vento come l'importatore storico. Mantiene gli zeri classificati e segnala le esclusioni. Controlla date, orari, tipi, intervalli e valori finiti. Il rischio residuo riguarda gli aggregati privi di CSV, dove lo zero da solo non prova un errore.

Ripetere python .github/scripts/generate-allsky-night-weather.py in due checkout isolati prima e dopo e confrontare nights per chiave nel JSON generato in docs/data/realtime. Eseguire python .github/scripts/test-bkl050-night-weather.py con pwsh. La prova copre il calcolo locale del publisher. Restano da verificare installazione su EAGLE, sorgente del 15 dicembre e lettura Android. Nessuna modifica ai dati storici o alla Safety Authority.


## Recupero offline CloudWatcher

Il 21 dicembre la cronologia locale del repository contiene il solo aggregato del 15 dicembre introdotto in 88a5c98e9. Nessun CSV di quella notte individuato. Import-AllSkyNightWeather.ps1 salta i file esistenti, anche quando il catalogo esclude la notte. Non usare l'importazione massiva come ripristino.

Da un checkout BKL-050 con una copia stabile del CSV EAGLE conservata fuori dal repository, eseguire il comando seguente adattando il percorso.

~~~text
python .github/scripts/recover-bkl050-night-weather.py 20261215 ../CloudWatcher.csv
~~~

Il controllo legge in sequenza il CSV UTF-8 e calcola SHA-256 sull'intero file. Usa le ore locali dalle 19 incluse alle 06 escluse. Richiede campioni ordinati, univoci e classificati sufficienti. Confronta il riepilogo storico ricostruito con tutti i campi del JSON archiviato. In caso di discordanza fermarsi e verificare provenienza, finestra, campioni e arrotondamenti. Non adattare le misure per forzare la corrispondenza.

La corrispondenza degli aggregati non dimostra l'identità della serie. Il risultato review_required resta locale. Verificare separatamente provenienza, impronta, conteggi, estremi e campioni esclusi. Solo dopo revisione preparare una modifica tracciata e verificare il catalogo rigenerato e Android. Nessuna scrittura o pubblicazione dal comando.

Prova ripetibile con python .github/scripts/test-bkl050-night-weather.py. Per il 14 agosto, 3970 righe, 34 escluse e corrispondenza con entrambi i [riepiloghi di riferimento](evidence/BKL-050-CLOUDWATCHER-2026-12-21.json). Prova sintetica a cavallo della mezzanotte con limiti orari e 11 casi di rifiuto. Il CSV di agosto passato al comando per dicembre termina con codice 1. Nessuna ricostruzione effettiva del 15 dicembre.


## Finestra notturna AllSky

Q3-WX-02, 21 dicembre 2026. Difetto di copertura nel calcolo da CSV. Il generatore usava la durata della sessione anche oltre la finestra del publisher. Bastava attraversare la mezzanotte senza lacune interne per risultare completi. [Confronto sui quattro casi](evidence/BKL-050-NIGHT-WINDOW-2026-12-21.json).

| Notte iniziale 2026 | Risultato del ricalcolo |
| --- | --- |
| 16 luglio | 39591 secondi invece di 46791. Anche massima, vento e umidità ricalcolati |
| 10 agosto | Prima lettura alle 20:00:05. Notte parziale |
| 15 agosto | 39581 secondi invece di 39591 |
| 29 settembre | 39585 secondi invece di 39595 |

Confronto con 628541e85 su 282 riepiloghi. 278 identici. Le notti complete passano da 169 a 168. I campioni dalle 19 incluse alle 06 escluse concorrono alle statistiche. Se la prima o ultima lettura classificata dista almeno 60 secondi dal bordo, la notte risulta parziale. Le ore sono locali. Duplicati o inversioni temporali nella sequenza rendono incerta la copertura. Senza offset non si ricostruisce il tempo fisico durante il cambio di ora.

Eseguire python .github/scripts/test-bkl050-night-weather.py con pwsh. I quattro CSV reali producono gli stessi campi del publisher PowerShell isolato. I test sintetici coprono i limiti di 59 e 60 secondi, campioni esterni, duplicati e salti di orologio. Nessuna prova sul dispositivo. I dati originali restano immutati. La notte del 15 dicembre rimane sospesa per Q3-WX-01.


## Decodifica dei feed pubblicati

Il 22 dicembre una risposta simulata con un byte FF in una stringa JSON ha prodotto tre esiti ok nella sonda precedente. Il lettore sostituiva i byte non validi prima del controllo. La sonda ora legge il corpo e usa TextDecoder UTF-8 con fatal attivo prima di JSON.parse. Un carattere di sostituzione intenzionale codificato correttamente rimane valido. La modifica riguarda il controllo di pubblicazione, senza modifiche ai feed o ai lettori del portale.

Il test node .github/scripts/test-bkl050-observe-feeds.cjs su loopback verifica byte FF, sequenza incompleta e surrogato non valido su tre percorsi, oltre a testo Unicode valido, errori HTTP, sintassi e struttura. Una risposta simulata separata genera un errore durante la lettura del corpo. La sonda conserva lo stato solo se Playwright ha restituito una risposta. Errori precedenti rimangono request_error senza stato, anche quando il trasporto viene interrotto.

[Campione pubblico](evidence/BKL-050-FEED-DECODING-2026-12-22.json). Il controllo test-immersive-latest-consistency.cjs con Chrome su Pages ha confermato i sette campi previsti per ciascuna delle 27 sessioni del riepilogo rispetto al catalogo, il campo visivo e le misure mostrate su home e Stato. Tre risposte 200. Nessuna inferenza sulla disponibilità continua.


## Identificazione dei tre feed

Il 22 dicembre la sonda registrava tre successi per tre risposte sintetiche HTTP 200 contenenti solo {}. Il confronto successivo avrebbe respinto quei dati senza attribuire il problema ai singoli percorsi. Ora la sonda registra invalid_shape per ciascun percorso incompatibile e completa le tre richieste prima di segnalare il fallimento.

Per latest si controllano la versione 1.2, l'identificativo e la presenza di un oggetto metrics. Il catalogo richiede il profilo 1.5 VERSIONED_ANALYTICS_PROJECTION. Il riepilogo prodotto da home_session_summary espone soltanto sessions al primo livello. Catalogo e riepilogo devono contenere sessioni con identificativi unici e date reali in ordine cronologico all'interno di ciascuna coppia. La verifica riguarda i tre documenti pubblicati insieme alla sessione più recente. L'uguaglianza dei valori e la presenza della sessione più recente sono verificate separatamente in test-immersive-latest-consistency.cjs.

[Esiti locali e campione pubblico](evidence/BKL-050-FEED-CONTRACTS-2026-12-22.json). Il campo loopback registra per ogni scenario stato ed esito in ordine latest, catalogo, riepilogo. Eseguire node .github/scripts/test-bkl050-observe-feeds.cjs per i 16 scenari. Su Pages Chrome ha verificato i tre feed e la proiezione delle 27 sessioni, il campo visivo e le misure di home e Stato. Il test locale test-home-snapshot.cjs ha respinto nove identificativi non validi.


## Dati scientifici e UTF-8 nel browser

Il 22 dicembre su Chrome una risposta HTTP 200 con byte FF nel nome del bersaglio lasciava visibili la sessione del riepilogo, il campo visivo del pannello astronomico e sette pose nella pagina Stato. Il JSON restava sintatticamente valido dopo la sostituzione automatica del byte.

Il lettore condiviso readScienceJson ora decodifica i byte UTF-8 in modalità rigorosa prima del parsing, come la sonda. Home e Stato scartano la risposta danneggiata. La home mantiene disponibile la roadmap e rimanda al catalogo. Il pannello nasconde la vista del cielo e Stato conserva il meteo valido. Il ripristino avviene alla lettura valida successiva, verificata con aggiornamento manuale sulla home e ricarica su Stato. Nessuna modifica alle sorgenti, ai relay o al caricamento della roadmap.

[Esiti delle prove](evidence/BKL-050-BROWSER-UTF8-2026-12-22.json). Dalla radice del repository eseguire con Node i test .github/scripts/test-home-snapshot.cjs e .github/scripts/test-latest-observation.cjs. Servire la build strict su loopback, impostare DSG_TEST_BASE_URL alla radice con barra finale ed eseguire test-immersive-status-numbers.cjs, test-immersive-home-refresh.cjs e test-immersive-latest-consistency.cjs. Ripetere con DSG_ENGINE chromium, firefox e webkit. Per Chrome installato usare DSG_BROWSER_CHANNEL chrome soltanto con chromium.


## Decodifica della roadmap nel browser

Il 22 dicembre, durante un aggiornamento della home, Chrome accettava il package TEST-REFRESH anche quando nextMilestone conteneva il byte FF. La risposta HTTP 200 simulata passava i controlli strutturali dopo la sostituzione automatica del byte.

Il lettore readProjectionJson verifica i byte prima del parsing. Lo usano i punti di lettura della navigazione, della home, della roadmap, del centro documentale e di Architettura. Il nome readScienceJson rimane disponibile per i lettori scientifici. La home segnala la roadmap indisponibile, rimuove il vecchio titolo dalla navigazione e mantiene la sessione scientifica. Il successivo aggiornamento valido ripristina package e stato. Per le altre pagine si verifica il recupero al caricamento successivo.

[Esiti delle prove](evidence/BKL-050-ROADMAP-UTF8-2026-12-22.json). Eseguire node .github/scripts/test-bkl050-roadmap-reads.cjs con DSG_TEST_BASE_URL alla radice della build strict su loopback con barra finale. Per ogni motore si controlla una sola richiesta iniziale valida per pagina. Una richiesta fallita viene rimossa dalla memoria condivisa e un lettore successivo può avviare una seconda lettura. Restano attivi i controlli di identificativi, conteggi, percentuali e risposte tardive.


## Risposte UTF-8 non valide e copie di riserva

Il 22 dicembre su Chrome una risposta simulata HTTP 200 con byte FF in un campo testuale della telemetria non attivava il passaggio al file di riserva. La pagina Stato usa ora readProjectionJson anche per le letture dei due canali e delle rispettive copie locali. Restano invariati ordine delle richieste, criteri di freschezza, gestione delle risposte tardive e calcolo del punteggio.

Con risposta primaria danneggiata si legge la sola copia del canale interessato. Se anche la copia risulta danneggiata, la pagina rimuove i valori di quel canale. Il guasto EAGLE lascia disponibile la temperatura simulata di 17 gradi, mentre il guasto della telemetria lascia visibile il punteggio EAGLE valido. Con entrambi i canali indisponibili si rimuovono i valori precedenti. Il ciclo successivo con dati validi recupera entrambe le viste. Nessuna modifica a relay, collector o Safety Authority.

[Esiti locali](evidence/BKL-050-CHANNELS-UTF8-2026-12-22.json). Servire la build strict su loopback con DSG_TEST_BASE_URL alla radice con barra finale. Eseguire con Node .github/scripts/test-immersive-status-expiry.cjs e .github/scripts/test-immersive-status-numbers.cjs per ogni DSG_ENGINE. Le risposte dei canali sono simulate. Il test delle risposte tardive ritarda la lettura dei byte. Eseguire anche node --test .github/scripts/test-eagle-health-portal-failure-injection.mjs per gli otto controlli isolati.


## Misure assenti nel dettaglio sessione

Il 22 dicembre Chrome mostrava un RMS totale di 0,000 secondi di arco per il 17 ottobre, privo di misura. Quattro sessioni su 27 hanno RMS nullo e cinque sono prive di coordinate. Il dettaglio usa la stessa voce del catalogo per riepilogo e coordinate, eliminando la seconda lettura asincrona delle coordinate. Il controllo indipendente della pubblicazione resta attivo.

RMS e integrazione richiedono numeri finiti non negativi. RA appartiene a [0,360), DEC a [-90,90]. La coppia richiede origine canonical-session-metrics o governed-registry. Con dati incompleti compare Non disponibile. Gli zeri validi conservano le unità.

[Esiti locali](evidence/BKL-050-DETAIL-METADATA-2026-12-22.json). Servire la build strict su loopback, impostare DSG_TEST_BASE_URL con barra finale e DSG_ENGINE per ciascun motore ed eseguire node .github/scripts/test-bkl050-detail-metadata.cjs.


## Identificazione univoca delle sessioni

Il 22 dicembre otto risposte simulate superavano indebitamente il caricamento del catalogo. Con due voci per lo stesso identificativo, la lista manteneva entrambe mentre la ricerca per ID restituiva solo la seconda. Ora loadCatalog valida i byte UTF-8, il profilo 1.5 VERSIONED_ANALYTICS_PROJECTION e la presenza della lista. Controlla identificativi presenti e univoci, date reali in ordine cronologico e corrispondenza della data osservativa con la prima data. Un errore interrompe il caricamento prima di creare indici. La risposta valida successiva ripristina il catalogo. Il percorso indipendente di pubblicazione rimane invariato.

[Esiti locali](evidence/BKL-050-CATALOG-VALIDATION-2026-12-22.json). Eseguire node --test .github/scripts/test-bkl050-catalog-validation.mjs. Su build strict locale con DSG_TEST_BASE_URL alla radice ed eventuale DSG_BROWSER_CHANNEL, eseguire con Node test-bkl050-catalog-refresh.cjs e test-immersive-detail-refresh.cjs da .github/scripts per ogni DSG_ENGINE. Le tre sessioni simulate nel test di coerenza ora hanno date osservazionali corrispondenti agli identificativi.


## Date negli aggiornamenti periodici

Il 22 dicembre Chrome dichiarava aggiornato il catalogo dopo una risposta HTTP 200 simulata con date di osservazione diverse da quelle degli identificativi. La lettura periodica indipendente getCurrentSessions usa ora lo stesso controllo delle identità del primo caricamento. Una data assente o discordante, un giorno impossibile o un intervallo invertito invalidano la risposta anche se riguardano una voce diversa da quella selezionata. Restano invariati limite di 1000 sessioni, lettura senza cache, limiti di trasporto e percorso di caricamento foto.

Il dettaglio segnala il catalogo indisponibile conservando i metadati precedenti. Mission Control ritira i collegamenti recenti. Una risposta valida ripristina lo stato aggiornato e i collegamenti. [Esiti locali](evidence/BKL-050-LIVE-IDENTITY-2026-12-22.json). Eseguire node --test .github/scripts/test-scientific-session-publication.mjs. Su build strict locale con DSG_TEST_BASE_URL alla radice eseguire con Node test-immersive-detail-refresh.cjs e test-immersive-mission-refresh.cjs da .github/scripts per ciascun DSG_ENGINE.


## Provenienza delle misure nella pagina Stato

Il 22 dicembre su Chrome una proiezione sintetica corrente di un computer diverso da EAGLE30154 mostrava TESTCPU al 23% e 100/100 nel pannello EAGLE. Difetto Major di attribuzione riprodotto nella build precedente e corretto nel lettore. Non sono stati osservati dati reali di un altro computer.

La pagina verifica versione 1.0, host EAGLE30154 e sorgente DSG.EagleHostHealthCollector per EAGLE, oltre al componente della proiezione. Per lo stato osservatorio richiede versione 1.1 e source_instance EAGLE30154. Il solo segnaposto di riserva UNKNOWN con sorgente nulla non fornisce misure. I controlli precedono la registrazione degli orari. Una sorgente respinta non impedisce la lettura di una copia valida precedente. Se anche la copia viene respinta, il canale diventa indisponibile. Restano indipendenti i due canali.

Si verifica la coerenza dei campi dichiarati, senza autenticare il dispositivo. Nessun accesso ai relay operativi e nessuna modifica a collector, regole di comando o Safety Authority. [Evidenza](evidence/BKL-050-STATUS-SOURCE-2026-12-22.json). Ripetere node --test .github/scripts/test-eagle-health-portal-failure-injection.mjs e le prove browser descritte nel rapporto di compatibilita.


## Coerenza del riepilogo EAGLE

Il 22 dicembre Chrome mostrava 100/100 con HEALTHY e THRESHOLD_EXCEEDED su dati simulati. La pagina ora verifica la motivazione prima di pubblicare le misure. HEALTHY richiede ALL_REQUIRED_SIGNALS_HEALTHY, DEGRADED richiede THRESHOLD_EXCEEDED e UNKNOWN richiede POLICY_NOT_ACTIVATED. UNAVAILABLE richiede testo non vuoto. Le soglie e la valutazione su campioni multipli restano al produttore. Nessun accesso ai dispositivi.

Eseguire node --test .github/scripts/test-eagle-health-portal-failure-injection.mjs. [Risultati](evidence/BKL-050-STATUS-SUMMARY-2026-12-22.json).


## Punteggio di archivio

Il 22 dicembre in una VM Node il consumer mostrava 100/100 con zero domini comparabili cambiando in memoria score_status e score. Il file originale resta UNAVAILABLE. La pagina verifica ora contratto, origine, regole, sette domini distinti, tempi, comparabilita e coerenza del risultato prima di aggiornare la tabella. Non calcola lo stato corrente da dati storici. Il controllo esclude anche etichette live e byte UTF-8 invalidi. Nessun dispositivo coinvolto.

Verificati generate-bkl-036-f3-health-score.mjs senza scrittura e i validatori F3 e F5. [Esiti](evidence/BKL-050-STATUS-ARCHIVE-2026-12-22.json).


## Identità delle sessioni e percorsi RAW

Il 23 dicembre il verificatore precedente ha accettato sessioni sintetiche con il 29 febbraio 2026, date invertite o mese discordante. Un RAW fuori dalla gerarchia prevista restava escluso dal conteggio. Il controllo ora rifiuta questi casi prima di dichiarare un esito. Verifica schema 1.0, stato COMPLETE, identificativo, anno e mese di inizio, date locali e ordine temporale. Le prove includono il passaggio di anno, il giorno bisestile e due orari con offset distinti al ritorno all'ora solare. Non verifica le regole del fuso geografico.

[Risultati aggregati](evidence/BKL-050-RAW-IDENTITY-2026-12-23.json). In locale 16 test superati e uno saltato per indisponibilità dei collegamenti simbolici di directory. La CI verifica anche la conservazione della baseline. Su 33 sessioni, 186 RAW coincidono con i manifest e 21 restano difformi. Nessun RAW aggiuntivo privo di riferimento. Q3-RAW-01 resta aperta. L'eventuale ripristino degli originali richiede ancora la decisione dell'Owner.

Eseguire dalla radice con Python 3.13. La seconda verifica restituisce 0 se la baseline resta preservata e non compaiono nuove anomalie. La terza restituisce 1 finché persistono le discrepanze storiche.

~~~text
python .github/scripts/test-bkl050-raw-integrity.py
python .github/scripts/audit-bkl050-raw-integrity.py --regression
python .github/scripts/audit-bkl050-raw-integrity.py
~~~


## Percorsi dei pacchetti di sessione

Il 23 dicembre la proiezione pubblica iniziale conteneva 20 pacchetti verificati e sette non validi. I sette manifest usano separatori Windows. La build ora interpreta i separatori prima di controllare percorso relativo e duplicati. Nessuna modifica a byte, impronte, manifest o KPI.

Le sessioni del 10, 14 e 15 agosto passano a VERIFIED con 15 file corrispondenti. Il 14, 15 e 16 luglio risultano INCOMPLETE con 0/7 ciascuna. Il controllo indipendente sui blob Git del catalogo rileva 149 RAW esatti e 21 difformi su 170. I 37 RAW delle altre sei sessioni senza report non rientrano nella proiezione.

Resta INVALID la sessione del 31 agosto. Oltre a sette RAW esatti il manifest include un file di metriche normalizzate fuori dal perimetro ammesso. La dimensione e l'impronta dichiarate corrispondono alla versione storica c73ea2f79 di 1.243 byte. La versione corrente occupa 3.330 byte. Non ignorare la voce o sostituire il file corrente con quello storico. Riesaminare il perimetro con il responsabile del contratto AP-014 prima di qualsiasi modifica al manifest.

[Confronto e prove](evidence/BKL-050-TRANSFER-PATHS-2026-12-23.json). Eseguire i test Node test-session-package-transfer.mjs e il generatore generate-session-package-transfer.mjs prima con --write e poi con --check dalla radice, usando i percorsi sotto .github/scripts. La proiezione generata resta fuori da Git.


## Coerenza delle ricevute di sessione

Il 23 dicembre due test negativi hanno riprodotto l'accettazione di date impossibili e conteggi incompatibili con lo stato. Il lettore ora verifica il calendario, l'ordine delle date e la relazione tra stato e conteggio prima di consegnare la raccolta alle viste. Il generatore esclude gli identificativi temporalmente impossibili e azzera il conteggio in caso di percorso risolto fuori dalla sessione.

Sul catalogo corrente il controllo generate-session-package-transfer.mjs --check conferma le 27 ricevute esistenti. Il 31 agosto resta INVALID per il file di metriche fuori perimetro. I 21 RAW difformi di luglio restano aperti. [Evidenza](evidence/BKL-050-RECEIPT-STATES-2026-12-23.json).


## Verifica delle ricevute pubblicate

Il controllo successivo al deploy ricostruisce le ricevute dal catalogo e dai file del commit pubblicato con la stessa funzione della build. Confronta tutti i campi JSON, inclusi stato, identificativo, ordine, conteggi e riferimento al manifest. Anche una risposta HTTP 200 fallisce se le ricevute differiscono. I dati della risposta non vengono stampati. Il controllo segnala differenze di pubblicazione. Non sostituisce la verifica indipendente dei blob Git e non certifica la completezza dei singoli pacchetti.

Il 23 dicembre la prova locale su Pages ha confermato 27 corrispondenze, incluse tre sessioni incomplete e una non valida. Q3-RAW-01 resta aperta. [Prove](evidence/BKL-050-PUBLISHED-RECEIPTS-2026-12-23.json). Eseguire node --test .github/scripts/test-session-package-transfer.mjs e, con Playwright installato, node .github/scripts/test-bkl050-observe-feeds.cjs.


## Validazione dei campioni prima della media

Q3-WX-01 resta aperta. Nel caso sintetico con umidità 101 e 50 la media arrotondata era 76. Con vento -1 e 2 risultava 0,5. I valori aggregati superavano i controlli pur derivando da misure impossibili. Anche l'importatore storico accettava una temperatura classificata di 999. Correzione preventiva nel generatore e nei due script PowerShell. Una misura numerica classificata fuori dai limiti interrompe il calcolo. L'importatore valida tutte le notti prima di scrivere. Questa precauzione non garantisce il ripristino in caso di guasto del disco.

Eseguire python .github/scripts/test-bkl050-night-weather.py con pwsh. Ripetuto localmente con powershell.exe al posto di pwsh. Sette casi di rifiuto per ciascun percorso, controllo dello zero valido e delle righe non classificate, seconda notte difettosa senza scritture e due notti valide. Le prove isolano il calcolo ed escludono rete, checkout e pubblicazione.

Su 33 CSV, tutti i 128774 campioni classificati rispettano i limiti. Catalogo rigenerato identico per le 282 notti. Il 15 dicembre rimane escluso in attesa del CSV originale. Nessuna installazione su EAGLE o verifica Android. [Evidenza e impronta del catalogo](evidence/BKL-050-WEATHER-SAMPLES-2026-12-23.json).


## Q3-ANDROID-01 dati meteo offline

Major aperto, 23 dicembre. Il modulo GitHub 0.2.6 non contiene il lettore della copia di sviluppo 0.2.14 build 16. La verifica riguarda tale copia isolata. La versione installata e la distribuzione Play non sono state controllate.

Il confronto delle 33 notti incluse con le stesse chiavi del catalogo da 282 notti rileva 33 campi pioggia mancanti e sei notti con altre differenze. Offline la massima del 14 agosto arriva a 999 gradi e la minima del 7 settembre a zero. La vecchia cache simulata reintroduce anche il 15 dicembre. Una riga booleana nella cache provoca JSONException. Una notte rimossa dal catalogo remoto riappare dalla copia inclusa.

Il candidato locale aggiorna le 33 notti, valida il documento prima di scrivere in una cache distinta, privilegia il catalogo valido completo e filtra la vecchia cache in assenza del nuovo formato. Con rete simulata valida il 14 agosto riporta 36,8 gradi e il 7 settembre 21,1 anche dopo il ritorno offline. Con catalogo privo del 14 agosto restano 281 notti anche alla rilettura. Il 23-25 novembre restituisce 49%, 10% e 41%. In assenza di una nuova cache valida il recupero locale potrebbe ancora riproporre dati superati. Verificare migrazione, scadenza, scrittura interrotta e uso su dispositivo prima del rilascio.

Eseguire python .github/scripts/audit-bkl050-weather-asset.py con il percorso di cloudwatcher_nights.json e quello del catalogo generato. Il confronto richiede le date dei CSV di questo checkout. Esito 1 sulla copia iniziale e 0 sulla candidata. Con Gradle 8.13 e JDK 17 eseguire :app:testDebugUnitTest nella copia candidata isolata. Passano 11 test esistenti e 3 nuovi. La prova separata su JVM usa sostituti locali per Context, AtomicFile e HTTPS. Nessuna firma o installazione. Il pacchetto di revisione rimane locale. [Evidenza e impronte](evidence/BKL-050-ANDROID-WEATHER-2026-12-23.json).


## Cache meteo su Android 15 emulato

Il 23 dicembre la prova del candidato 0.2.14 ha usato JSONObject e AtomicFile della piattaforma API 35. APK debug separato, privo di permesso Internet. Risposte HTTPS simulate con una copia del catalogo verificato. I tre file di produzione del candidato isolato coincidono con quelli della copia compilata. Controllati anche i tre asset inclusi nell'APK di prova.

Il primo avvio ha segnalato una seconda registrazione del simulatore HTTP e viene escluso. Due successivi avvii a freddo del processo hanno prodotto [rapporti identici](evidence/BKL-050-ANDROID-API35-2026-12-23.json). Senza rete o con vecchia cache danneggiata si leggono 33 notti. Con vecchia cache contenente il valore sentinella, aggiornamento valido, ritorno offline e scrittura annullata con failWrite restano 282 notti. Rimossa nella simulazione la notte del 14 agosto, restano 281 notti anche offline e dopo risposte con sentinella o UTF-8 invalido. Il 15 dicembre rimane assente. Le prove controllano anche la minima del 7 settembre e, quando presente, la massima del 14 agosto.

Nel pacchetto di prova locale usare soltanto il dispositivo virtuale dedicato e il pacchetto debug it.digitalstargate.bkl050probe. Ogni avvio ripulisce la propria cache. Attendere DONE e salvare separatamente i rapporti di due processi distinti. Eseguire python .github/scripts/check-bkl050-android-weather-replay.py report1.txt report2.txt. Il controllo confronta il contenuto atteso, non dimostra l'origine dei file. Sei casi negativi respinti. Restano aperti Q3-ANDROID-01, integrazione nel client, prova del percorso visivo e della migrazione su dispositivo fisico, rete reale e arresto improvviso durante una scrittura.


## Notti mancanti nello storico Android

Il 23 dicembre la schermata della copia isolata 0.2.14 permetteva di selezionare il 15 dicembre sul grafico, ma il pulsante successivo al 14 passava al 16. Difetto di navigazione Minor associato a Q3-ANDROID-01. Il candidato aggiornato avanza di un giorno di calendario entro i limiti del periodo. Indica anche i pulsanti nella descrizione del grafico e segnala i cambi di data alle tecnologie assistive. La lettura vocale resta da verificare.

Su emulatore API 35 il 14 agosto offline mostra 26,3–36,8 gradi. Una risposta simulata non valida conserva la minima di 21,1 del 7 settembre. Il 15 dicembre non mostra misure. Dal 13 al 19 dicembre risultano quattro notti complete, due parziali e una mancante. Dal 20 novembre al 19 dicembre sono 25 complete, tre parziali e due mancanti. Quote, estremi e medie coincidono con il calcolo indipendente sul catalogo.

Con il pacchetto di prova locale eseguire python .github/scripts/check-bkl050-android-weather-ui.py snapshots. Il controllo fallisce sul passaggio dal 14 al 16 nella versione precedente. Sulla candidata verifica 12 istantanee UIAutomator in italiano, inclusi i testi dopo il tocco sul grafico e il focus dopo Tab, Invio, freccia su e Invio. Escluse le finestre di sistema e le letture di caricamento. Superati i 14 test unitari nella copia completa. [Valori, scenari e impronte](evidence/BKL-050-ANDROID-UI-2026-12-23.json). Nessuna installazione sul telefono. Restano da verificare integrazione, rete reale, TalkBack e migrazione.


## Catalogo Android via HTTPS

Il 23 dicembre il lettore del candidato 0.2.14 ha interrogato il catalogo reale su GitHub Pages da un emulatore Android 15 API 35. Il pacchetto di prova separato includeva un solo asset JSON con 33 notti. Verificata la corrispondenza dei file di produzione con il candidato locale. La copia di riferimento scaricata separatamente alle 20:04 UTC contiene 282 notti.

| Avvio a freddo | Rete attiva | Cache prima e dopo | Notti lette |
| --- | --- | --- | --- |
| Iniziale | No | Assente, assente | 33 |
| HTTPS | Sì | Assente, presente | 282 |
| Nuovo processo offline | No | Presente, presente | 282 |

Ogni campo delle notti ottenute e salvate coincide con il catalogo di riferimento, inclusi i dati del 14 agosto e del 7 settembre. Il 15 dicembre rimane assente. Esclusi due avvii con timeout del comando Android. Il controllo riguarda il contenuto e la persistenza. Non misura la latenza del portale o la disponibilità continua.

Nel pacchetto locale eseguire python check-bkl050-android-weather-https.py evidence. Il verificatore richiede tre PID distinti, controlla stati della rete e della cache, date, tipi e valori. Otto alterazioni respinte. La provenienza dei file richiede il riscontro separato della sessione di acquisizione. [Evidenza e impronte](evidence/BKL-050-ANDROID-HTTPS-2026-12-23.json). Q3-ANDROID-01 resta aperto per integrazione, aggiornamento su dispositivo fisico e prova con TalkBack. Nessuna distribuzione.


## Meteo nei pacchetti Android

Il 23 dicembre 2026 la verifica della versione 0.2.15 (17) ha rilevato gli stessi dati nel sorgente, nell'APK e nell'AAB locali. Manca rain_condition su 33 notti e sei presentano ulteriori differenze. Il 14 agosto la massima risulta 999 invece di 36,8 gradi. Il 7 settembre la minima risulta 0 invece di 21,1.

Nella copia isolata i cinque file corretti portano tutte le 33 notti incluse in linea con il riferimento di 282 notti. Verificata anche l'identità dei byte del JSON tra sorgente e pacchetti. Il 15 dicembre rimane escluso in attesa di dati validi (Q3-WX-01).

Per ripetere il confronto eseguire dalla radice del manuale `python .github/scripts/audit-bkl050-weather-asset.py PACCHETTO CATALOGO.json` separatamente su APK e AAB, con il riferimento identificato dal digest nelle evidenze. Usare `python .github/scripts/test-bkl050-weather-asset.py` per i cinque test del verificatore.

La build isolata conserva ottimizzazione e riduzione delle risorse, senza firma. Superati 14 test JVM in ciascuna variante debug e release. Restano da verificare integrazione nel progetto Android, esecuzione della release su dispositivo fisico e versione distribuita su Google Play. Nessuna pubblicazione effettuata.

[Evidenze](evidence/BKL-050-ANDROID-PACKAGES-2026-12-23.json)


## Inventario e ricevute del 31 agosto

Il contratto runtime AP-014 impone di includere ogni file dichiarato dal manifest. Il generatore delle ricevute accetta solo percorsi sotto `raw/`. Il controllo dei contenuti nella promozione verifica anche le voci esterne a quella cartella e può quindi riuscire mentre la ricevuta risulta `INVALID`.

Il 23 dicembre 2026 la prova sintetica ha riprodotto il problema con due percorsi. La rigenerazione del manifest dopo la creazione di `normalized/session-metrics.json` include le metriche e il successivo aggiornamento ne invalida anche l'impronta. Un file di prova nel percorso PDF usato da `Import-ExistingSession.ps1` produce la stessa incompatibilità anche senza metriche. Il test copre il percorso del report, non esegue l'importazione e non valuta un PDF reale.

Per ripetere la prova dalla radice usare `pwsh -NoProfile -File .github/scripts/test-bkl050-manifest-boundary.ps1 -Lab ../prova-inventario` con una nuova cartella esterna. Ripetere con `powershell.exe` e una seconda cartella. I dieci esiti per interprete coincidono. Creare le metriche dopo il manifest mantiene la ricevuta valida anche dopo un aggiornamento. Alterando un RAW a parità di dimensione il controllo rileva l'impronta errata e la ricevuta passa a `INCOMPLETE` con tre file verificati su quattro.

In una prova separata su copia della sessione del 31 agosto, il generatore sperimentale ha escluso solo il percorso delle metriche dall'inventario. I sette RAW hanno mantenuto le dimensioni e le impronte originali. Il controllo dei contenuti e la ricevuta sulla copia sono positivi. Restano esclusi dalla prova i controlli Git di ascendenza e perimetro, il runtime EAGLE e la promozione.

Rischio di regressione alla rigenerazione del pacchetto. Sottoporre ad AP-014 la separazione fra inventario RAW e prodotti derivati, inclusa la gestione dei report importati. Conservare tutte le voci storiche e i controlli attuali. La sessione originale resta `INVALID` e le tre sessioni di luglio restano `INCOMPLETE`.

[Evidenze](evidence/BKL-050-MANIFEST-BOUNDARY-2026-12-23.json)


## Regressione del perimetro degli inventari

Dal 24 dicembre 2026 il controllo documentale esegue `python .github/scripts/audit-bkl050-raw-integrity.py --regression` con una verifica aggiuntiva sulle dichiarazioni esterne a `raw/`. La scansione legge i blob di HEAD. Per nuove sessioni l'inventario della ricevuta deve contenere solo RAW. Per il 31 agosto viene confrontata l'impronta SHA-256 della singola dichiarazione storica delle metriche, serializzata in JSON con chiavi ordinate. Rimozione, sostituzione, duplicazione o aggiunta di una voce esterna producono una regressione. Una rettifica autorizzata richiederà la revisione esplicita di questo riferimento.

Sui dati sintetici con RAW esatti il controllo precedente accettava sia un report sia le metriche aggiunte al manifest. Il controllo aggiornato respinge entrambi e continua ad accettare il caso con soli RAW. I percorsi RAW ambigui o incompatibili con la ricevuta interrompono la verifica. Ripetere i test con `python .github/scripts/test-bkl050-raw-integrity.py`. In locale 18 test superati su 19, uno omesso per indisponibilità dei collegamenti simbolici a directory. Superata anche la prova di recupero e ripristino di luglio in ambiente temporaneo.

Su 33 sessioni, 207 RAW censiti, 186 esatti e 21 con differenze riproducibili nei fine riga. Una dichiarazione esterna storica, zero sessioni con nuove divergenze. `exact_match` riguarda i RAW e resta falso. Il controllo documentale non modifica il flusso di deploy, il produttore, le evidenze o la validazione delle ricevute. La sessione del 31 agosto resta `INVALID`. Restano 23 ricevute verificate su 27.

[Evidenze](evidence/BKL-050-MANIFEST-REGRESSION-2026-12-24.json)


## Lacuna di osservazione del 23 dicembre

PR #1095 integrata e verificata su Pages. Q2 e Q8. Storico del 23 dicembre con 92 letture HTML e 92 JSON valide. Una cancellazione documentata prima delle sonde. Disponibilà continua non dimostrata. Q10 aperta. [Analisi](BKL-050-SECURITY-ASSESSMENT-2026-12-17.md#lacuna-di-osservazione-del-23-dicembre)


## Letture HTML prima del browser

PR #1097 integrata e verificata su Pages. Q2 e Q8. Letture HTML anticipate rispetto al browser, storico compatibile con le cancellazioni precedenti e con esiti HTML parzialmente disponibili. Q10 aperta. [Analisi](BKL-050-SECURITY-ASSESSMENT-2026-12-17.md#letture-html-prima-del-browser)


## Durate e campi duplicati nel catalogo AllSky

Il 24 dicembre abbiamo riprodotto un difetto di validazione con dati sintetici. Il generatore accettava 2.147.483.648 secondi per uno stato del cielo. Il validatore Kotlin del candidato 0.2.15 limita ciascun valore a Int.MAX_VALUE e in questo caso rifiuterebbe il catalogo completo. Anche un doppio campo max poteva nascondere la sentinella 999. Severità Minor per la pubblicazione, senza casi osservati nelle 283 notti.

Il generatore ora interrompe la build prima di scrivere il catalogo se un campo JSON compare due volte, anche dentro seconds, o se la somma supera 43.200 secondi. Il limite copre la finestra locale dalle 19 alle 06 con una possibile ora ripetuta. Non certifica la copertura temporale di ogni singola notte. Eseguire python .github/scripts/test-bkl050-night-weather.py e python .github/scripts/generate-allsky-night-weather.py. I quattro casi prima accettati vengono respinti. Il test conserva il catalogo precedente e ammette il limite esatto. Il file reale ha la stessa impronta prima e dopo.

Nel [riscontro del 24 dicembre](evidence/BKL-050-WEATHER-CONTRACT-2026-12-24.json) le 282 notti precedenti sono invariate. La notte del 23 dicembre conserva gli indicatori di osservazione parziale e pioggia. La notte del 15 dicembre resta esclusa in attesa del CSV. I 33 record incorporati in ciascun pacchetto APK e AAB isolato coincidono con il catalogo. Il test JVM sul candidato ha respinto sette alterazioni separate di temperatura, umidità, flag parziale, ora, vento, pioggia e durate. Il recupero in memoria conserva le altre 282 notti. Restano da verificare su dispositivo fisico rete, persistenza e interfaccia. Nessuna distribuzione.


## Verifica degli input CloudWatcher

Il 24 dicembre abbiamo riprodotto un difetto Major della ricostruzione offline. In un caso sintetico il valore 6_0 veniva interpretato come 60 da Python e scartato dal programma PowerShell. Una riga con condizione clear minuscola produceva la divergenza opposta. Con una massima storica di 999 e durate invariate il primo caso superava anche il confronto con lo storico. Le prove sono sintetiche e non permettono di stimare la temperatura del 15 dicembre.

[Confronto delle due versioni del calcolo PowerShell](evidence/BKL-050-WEATHER-INPUT-2026-12-24.json). Eseguita solo la parte di calcolo offline, dal commit storico 88a5c98e9 e dalla base b6e22c786. Il secondo caso mostra anche una differenza nel nome della chiave Clear. In entrambi i casi fermare il recupero e verificare il CSV originale.

Il generatore e la procedura di recupero condividono ora la lettura CSV rigorosa e i controlli su intestazioni, orari e campioni nella finestra. Sono ammessi i quattro stati osservati negli archivi, con grafia esatta, e numeri decimali finiti anche con esponente. Non correggere automaticamente valori ambigui. Eseguire python .github/scripts/test-bkl050-night-weather.py e python .github/scripts/generate-allsky-night-weather.py. Verificate due intestazioni non valide e otto casi rifiutati da entrambi i percorsi. Confermato il recupero di prova del 14 agosto. Impronta invariata su 283 notti. Nessuna modifica a EAGLE, ai CSV o alla Safety Authority. Q3-WX-01 richiede ancora la sorgente stabile del 15 dicembre.


## Recupero meteo e pioggia del 27 dicembre 2026

Q3-WX-01 resta Major. Nel recupero sintetico una data del 15 dicembre con spazio finale escludeva un campione Rain di 60 gradi prima della validazione. Il candidato da revisionare riportava massimo 10 e dry. A data corretta, lo stato errato Rian lasciava dry e massimo 60. Il lettore JSON del recupero accettava inoltre il secondo valore di una chiave duplicata.

Ora il recupero verifica il formato e la validità del timestamp prima di decidere se la riga appartiene alla notte. Usare un export stabile con date e orari validi anche fuori finestra. Il generatore CSV e il recupero ammettono Dry, Wet, Rain e Unknown dopo normalizzazione di spazi esterni e maiuscole. Lo stato Unknown non contribuisce alla classifica delle precipitazioni. Il recupero legge il riepilogo storico con lo stesso controllo di schema e duplicati del generatore. Nessun aggiornamento del publisher sul dispositivo.

Eseguire python .github/scripts/test-bkl050-night-weather.py con pwsh. Undici righe ambigue rifiutate da entrambi i percorsi, due casi di duplicati anche tramite CLI, quattro confronti offline PowerShell e replay del 14 agosto superati. Su copie temporanee dei 33 CSV e 254 JSON del commit dde4594487fe54ddf0a5bbc6f577d7f5dbccfcf0, eseguire il generatore prima e dopo la modifica. Entrambi producono 286 notti, 58495 byte e SHA-256 d7a1e7aea08e99182ad51b445e4bec04edd7f03c21de4a274d99523eafc5ee52. Il 15 dicembre rimane escluso. Serve il CSV CloudWatcher originale per valutare il recupero.


## Q3-ANDROID-01 aperto al 30 dicembre 2026

Il 30 dicembre 2026 il controllo Q3-ANDROID-01 ha trovato nei due pacchetti locali archiviati come 0.2.15 (17) il campo rain_condition assente per 33 notti e altri scostamenti per sei di queste. Il 14 agosto la massima nel dato incorporato vale 999 invece di 36,8 °C. La pubblicazione registrata il 28 dicembre non dimostra quali byte Google Play abbia consegnato o quali valori siano apparsi sul dispositivo.

[Confronto delle due coppie](evidence/BKL-050-ANDROID-RECHECK-2026-12-30.json) con 33 notti da CSV sul catalogo pubblico di 288 notti. Candidato isolato allineato. Restano integrazione autorizzata, prova dei pacchetti finali e verifica sul dispositivo con e senza rete, anche dopo aggiornamento con cache precedente.


## Durata delle notti complete, 30 dicembre 2026

Il validatore accettava 15 secondi classificati anche con estremi 19:00 e 05:59 e partial falso. Per una notte dichiarata completa il primo campione deve cadere nel primo minuto e l'ultimo a meno di 60 secondi dalle 06:00 escluse. Con campioni al secondo, all'inizio mancano da 0 a 59 secondi e alla fine da 1 a 59. La somma dei tre stati deve quindi lasciare scoperti da 1 a 118 secondi della finestra effettiva.

Il generatore usa zoneinfo e la banca dati IANA Europe/Rome (su Windows senza dati di sistema serve il pacchetto Python tzdata). Il test test-bkl050-night-weather.py copre i due limiti nelle notti del 28 marzo, 14 agosto e 24 ottobre 2026, rispettivamente di 10, 11 e 12 ore. Rifiuta durate di un cambio d'ora nella data sbagliata, estremi fuori tolleranza e 15 secondi dichiarati completi. La stessa durata parziale resta ammissibile. Il controllo aggregato non dimostra la continuità dei singoli campioni.

Rigenerazione isolata da 33 CSV e 256 JSON. Le 173 notti complete e le 115 parziali coincidono byte per byte con il catalogo pubblicato di 58905 byte, SHA-256 44ffd114d4a1c37b2fc19a07dd7b453d58bb9d19efe822a4e637a5ce5ca6efb2. Resta esclusa la notte del 15 dicembre con massima 999 e senza CSV nel repository. Nessuna modifica alle misure o al publisher EAGLE.


## Durata delle notti parziali, 31 dicembre 2026

Il generatore accettava 60 secondi classificati tra due estremi entrambi alle 19:00. Con estremi al minuto e campioni al secondo la distanza massima in questo esempio è 59 secondi. Il limite generale di dodici ore lasciava passare anche orari diurni, intervalli invertiti e minuti inesistenti al cambio primaverile.

Il controllo usa la finestra locale dalle 19 incluse alle 06 escluse, nel fuso Europe/Rome. Considera il primo istante possibile del minuto iniziale e l'ultimo secondo possibile di quello finale. Per l'ora autunnale ripetuta conserva entrambe le interpretazioni. Questo limite verifica la plausibilità della somma di Clear, Cloudy e Overcast. Non ricostruisce i campioni mancanti.

La suite test-bkl050-night-weather.py confronta tutti i 1440 minuti di tre date con una enumerazione indipendente in UTC. Le notti del 14 agosto, 28 marzo e 24 ottobre 2026 contengono rispettivamente 660, 600 e 720 minuti reali. Coperti 14 casi di limite o rifiuto, compreso il passaggio da 02:59 a 02:00 durante il ritorno all'ora solare. Aggiornato il caso sintetico che attribuiva 43200 secondi a un solo minuto. La prova su più archivi verifica che un secondo record invalido lasci intatto il catalogo precedente.

Il catalogo rigenerato in isolamento da 33 CSV e 256 JSON coincide con Pages. Restano 173 notti complete e 115 parziali, 58905 byte, SHA-256 44ffd114d4a1c37b2fc19a07dd7b453d58bb9d19efe822a4e637a5ce5ca6efb2. Q3-WX-01 aperto. Manca il CSV originale del 15 dicembre. Nessuna modifica ad archivi, EAGLE o app Android.


## Campioni CloudWatcher al cambio di ora, 31 dicembre 2026

Il controllo degli aggregati introdotto con la PR #1337 ha evidenziato una divergenza a monte. L'importatore PowerShell classificava come completa una sequenza di 39540 secondi nella notte di 12 ore del 24 ottobre 2026. Ordinando per ora locale le due sequenze dalle 02 si mescolavano. Nel campione sintetico con condizioni diverse sono stati attribuiti 1860 secondi alla seconda sequenza senza poter distinguere i due passaggi.

I tre calcoli conservano l'ordine di acquisizione nella notte autunnale. Gli orari privi di offset non permettono di certificare la copertura della seconda ora. La durata resta parziale. Le letture classificate contribuiscono alle misure anche quando l'orologio torna indietro. Gli orari che non avanzano non aggiungono durata. Dopo un arretramento si esclude anche il primo intervallo che scavalca quel tratto. In primavera si sottrae il salto di orologio e si rifiutano i minuti locali inesistenti.

Prove sintetiche con campioni ogni 30 secondi generati da UTC e poi privati dell'offset. Stessi risultati nel generatore Python e nelle sole parti di calcolo di Publish-AllSkyNightWeather.ps1 e Import-AllSkyNightWeather.ps1, tenendo conto del campo pioggia assente nello storico.

| Caso | Esito |
| --- | --- |
| 28 marzo, salto primaverile | 35940 secondi, completa |
| 29 marzo alle 02:30 locali | Rifiuto prima della pubblicazione |
| 24 ottobre, sequenza ripetuta con cielo diverso | 39510 secondi, parziale. Massima di 16 gradi conservata |
| 24 ottobre, seconda sequenza assente | 39540 secondi, parziale |

La suite test-bkl050-night-weather.py include il confronto con quattro CSV reali ordinari. Rigenerazione da 33 CSV e 256 JSON identica al catalogo pubblicato di 288 notti. Le prove dei cambi di ora sono sintetiche. Nessun aggiornamento del sistema EAGLE o degli archivi. Q3-WX-01 resta aperto per il CSV mancante del 15 dicembre.


## Status con relay sospeso, 31 dicembre 2026

[Campione di rete e tempi di passaggio alla riserva](evidence/BKL-050-RUNTIME-2026-12-31.json). In Chrome, contesto nuovo per percorso, lingua it-IT, osservazione fino a 6,5 secondi dopo DOMContentLoaded. Su 12 pagine e 792 richieste nessuna eccezione di pagina. Due fetch interrotti sulla home (CASDA e HEALPix) non dimostrano indisponibilità dei servizi. Su Status due HTTP 404 del relay seguiti da HTTP 200 dei file locali di osservatorio ed EAGLE. I codici HTTP non garantiscono dati correnti. Nessuna deduzione sulla causa dei 404.

**Q3-STATUS-WAIT, gravità media.** Se il relay non conclude la richiesta, la versione precedente poteva attendere indefinitamente senza consultare la riserva e accumulare richieste a ogni ciclo. Tre prove inizialmente fallite coprono attesa delle intestazioni, corpo incompleto ed entrambe le fonti sospese. La correzione annulla la singola lettura dopo sei secondi, incluso il corpo. Due tentativi lasciano circa tre secondi sul periodo di 15 in condizioni normali. I timer possono subire ritardi nelle schede in background. Anche la lettura singola dell'ultima osservazione usa il limite. Nessuna modifica alla validazione dei dati o alla Safety Authority.

Eseguire `node --test .github/scripts/test-eagle-health-portal-failure-injection.mjs` (13 prove superate). Per la verifica browser aprire Status con Playwright sostituendo solo observatory-status.js con il candidato locale e trattenendo senza risposta le due richieste /v1/ del relay. Osservare per otto secondi dopo DOMContentLoaded. In Chrome, Firefox e WebKit entrambi i file di riserva sono stati richiesti entro 6,4 secondi dalla rispettiva richiesta intercettata, senza eccezioni di pagina. I tempi misurano gli eventi di rete osservati dal driver. Ripetere sul candidato finale.


## Diagnosi delle risposte del relay, 31 dicembre 2026

Due campioni pubblici in sola lettura alle 08:34 e 08:37 UTC. In entrambi GET /health ha restituito HTTP 200 RUNNING. GET /v1/observatory-status e GET /v1/eagle-health hanno restituito HTTP 404 con codice snapshot_unavailable. Nel secondo campione i due JSON statici sotto data/realtime hanno restituito HTTP 200 e qualità UNKNOWN. La rilevazione dell'osservatorio risale al 16 agosto 2026 alle 00:00 UTC, quella EAGLE non ha data.

Nel codice di riferimento infrastructure/telemetry-relay/app.py la funzione write_store distingue snapshot_not_found, snapshot_unavailable e il caso di percorso ignoto. Il secondo codice copre errori di decodifica o di validazione della freschezza. Il campione non identifica la causa a monte e non prova quale revisione sia in produzione. **Q3-RELAY-01 aperto.** Verificare alla prima telemetria reale disponibile entrambe le letture remote, identità, orari e singoli segnali. Se il problema persiste durante la pubblicazione, confrontare con le ricevute del produttore autorizzato. Nessun invio al relay.

Prima dell'intervento la pagina annunciava aggiornamenti ogni 15 secondi anche in assenza di nuove misure. Ora specifica la frequenza dei controlli e riporta per ciascun canale origine e qualità della rilevazione complessiva. I segnali individuali conservano i propri controlli. Le regioni di stato vengono riscritte solo al cambio del messaggio. Con i dati pubblici e la pagina candidata in Chrome a 320 pixel entrambi i canali mostrano la copia di riserva con validità non confermata, senza overflow orizzontale. Nessuna prova di ascolto con lettore di schermo.

Build MkDocs Pages strict superata. Le 13 prove Node di test-eagle-health-portal-failure-injection.mjs e le simulazioni di test-immersive-status-expiry.cjs su Chrome, Firefox e WebKit hanno superato le verifiche. La suite browser include quattro controlli aggiuntivi su riserva e indisponibilità separate per canale.


## Struttura dei segnali su Status, 31 dicembre 2026

**Q3-STATUS-MAP, gravità media.** Con una risposta sintetica CURRENT, identità e orari validi ma raccolta vuota, la versione della PR #1354 non richiedeva la riserva. La prova in Chrome si fermava dopo 30 secondi in attesa di FALLBACK. La risposta poteva anche avanzare l'orario di riferimento senza una rilevazione utilizzabile. Non vi sono evidenze che il relay pubblico abbia fornito questa risposta.

Il browser controlla ora systems e signals prima di accettare i tempi. La raccolta deve essere un oggetto e, se la rilevazione è corrente o degradata e non scaduta, contenere almeno una voce conosciuta. Ogni voce conosciuta presente deve essere un oggetto con qualità testuale non vuota. Si conservano la compatibilità con segnali parziali e la copia statica EAGLE UNKNOWN senza segnali. Il controllo strutturale non garantisce da solo la validità dei singoli valori o la conformità completa allo schema.

Build strict e 13 test Node superati. Su Chrome, Firefox e WebKit eseguire test-immersive-status-expiry.cjs con la build servita in locale. Per entrambi i canali, raccolta vuota, assente, di tipo array, con sole chiavi sconosciute o con voce senza qualità attivano la riserva. Voci non strutturate su entrambe le fonti fanno rimuovere i dati precedenti. In tutti e sei gli scenari verificato il successivo recupero. Nessun invio al relay.

Il controllo pubblico alle 09:32 UTC ha restituito RUNNING e due snapshot_unavailable. Q3-RELAY-01 rimane aperto. Il monitor di coerenza delle osservazioni scientifiche non certifica la telemetria operativa.


## Identità delle sessioni meteo, 31 dicembre 2026

**Q3-WX-SESSION, gravità media.** Prima della correzione, una copia del CSV del 14 agosto nella cartella del 15 agosto produceva comunque un riepilogo per il 14. Il generatore usava la prima data, senza confrontare la sessione contenitore, e poteva ignorare nomi incompleti. Il difetto è stato riprodotto in isolamento. Nessuna incongruenza nei 33 CSV reali.

Per i file CloudWatcher_*.csv in raw/weather, il generatore confronta l'intera coppia di date con il nome della sessione, verifica il calendario e rifiuta intervalli invertiti prima di scrivere il catalogo. Non impone una durata fissa alla sessione. Restano i controlli sulla finestra notturna e sul contenuto. In caso di errore verificare la provenienza del CSV senza rinominare gli originali storici.

Eseguire python .github/scripts/test-bkl050-night-weather.py con pwsh. Su copie temporanee, una sessione corretta e cinque rifiuti verificati. Cartella errata, seconda data discordante, nome incompleto, data impossibile e intervallo invertito lasciano invariato il catalogo precedente anche con un JSON alternativo. Superati anche i confronti offline con PowerShell.

Rigenerazione isolata da 33 CSV e 256 JSON del commit 9800bb290. Identità con Pages su 58905 byte e 288 notti, SHA-256 44ffd114d4a1c37b2fc19a07dd7b453d58bb9d19efe822a4e637a5ce5ca6efb2. Nessun estremo a 999. Ultima notte presente 28 dicembre. Le notti del 29 e 30 non risultano disponibili nel campione. Nessuna inferenza sulle condizioni del cielo o sulla causa delle assenze. Q3-WX-01 rimane aperto per il CSV originale del 15 dicembre. Nessuna modifica a EAGLE o agli archivi.


## Ricevute e pubblicazione, 31 dicembre 2026

Il [controllo preliminare aggiornato](BKL-050-OPERATIVE-PLAN-2026-12-17.md#verifica-pacchetti) distingue una pubblicazione fedele da una ricevuta verificata. Confronta le identità delle sessioni tra catalogo e ricevute e segnala separatamente ogni stato diverso da VERIFIED. Tre pacchetti incompleti dal 14 al 16 luglio e uno invalido del 31 agosto. L'esito riguarda i documenti inclusi nel catalogo e non certifica il trasferimento fisico. Nessuna modifica a manifest, RAW o dati derivati storici.


## Promozione Git isolata del 31 agosto, 31 dicembre 2026

[Esito della simulazione](evidence/BKL-050-AUGUST-PROMOTION-2026-12-31.json) su 070d8715b. La prova estende il controllo dei contenuti alla storia Git, al perimetro del ramo e al ripristino. Dalla radice del checkout con Python, Git, Node e pwsh eseguire i due comandi separati.

~~~text
python .github/scripts/test-bkl050-august-promotion.py
python .github/scripts/test-promote-session-package.py
~~~

Il primo comando usa un repository temporaneo e un remoto locale con solo protocollo file. I dodici file della sessione e del report sono stati confrontati con i blob originali. La ricevuta iniziale risulta INVALID. Il validatore di promozione rifiuta la dimensione delle metriche normalizzate. Solo nella copia sperimentale viene esclusa dal manifest la dichiarazione storica di quelle metriche. Il file delle metriche resta presente.

La promozione locale con il codice del repository conserva un aggiornamento concorrente. Verificate entrambe le ascendenze e la differenza limitata al manifest. Gli altri undici file rimangono identici. La ricevuta sperimentale verifica sette RAW su sette. Ripetendo la promozione si ottiene lo stesso commit. Il revert locale ricostruisce lo stesso albero del ramo aggiornato prima della promozione e ripristina la ricevuta INVALID. Superati anche sei test sintetici separati con modifiche fuori perimetro, impronta errata, rinomina, conflitto, concorrenza e ripetizione.

**Decisione residua AP-014.** Definire come conservare la dichiarazione storica e distinguere i prodotti derivati nella rigenerazione del pacchetto. Il test non autorizza la modifica del manifest originale e non prova il trasferimento fisico su EAGLE. Il portale mantiene 23 pacchetti verificati su 27. I tre pacchetti incompleti di luglio richiedono un intervento distinto.


## Conservazione della dichiarazione del 31 agosto, 31 dicembre 2026

[Esito su copia con provenienza storica](evidence/BKL-050-AUGUST-HISTORY-2026-12-31.json). Eseguire con storia Git completa dalla radice del checkout.

~~~text
python .github/scripts/test-bkl050-august-promotion.py --retain-history
~~~

Verificata l'ascendenza di c73ea2f795472b34bb538840b96aa4f2d2e0585a e, sui byte delle metriche di quella revisione, la corrispondenza della dimensione e dell'impronta dichiarate. Nella sola copia temporanea la voce completa viene trasferita da files a historical_derivatives con il riferimento alla revisione. Il confronto dopo la promozione locale conferma la conservazione dei campi. Restano identici gli altri undici file. La ricevuta verifica sette RAW, la seconda promozione non cambia il commit e il ripristino ricostruisce l'albero precedente.

**Candidato non rilasciabile.** La scansione di tutti i 207 RAW, sostituendo in memoria solo il manifest candidato, mantiene gli stessi conteggi per classe. La regressione storica passa sulla versione originale e fallisce sulla copia con una sola differenza di perimetro. Il controllo esistente si aspetta la dichiarazione nella lista files. Il codice zero della prova indica che il rifiuto previsto si è verificato. Rimane distinto dall'integrità RAW esatta, ancora negativa per luglio.

Una migrazione richiede una decisione AP-014, verifica della provenienza anche dopo la rigenerazione, rifiuto di voci mancanti, duplicate o alterate e ripetizione delle prove di promozione e ripristino. Nessuna modifica applicata ai controlli di produzione, alle evidenze originali o al formato del produttore. La ricevuta pubblica rimane INVALID.


## Migrazione AP-014 del 31 agosto

PR #1373 integrata e verificata su Pages. Q3 e Q8. Migrazione AP-014 del 31 agosto autorizzata. Dichiarazione storica verificata, sette RAW su sette integri e 24 pacchetti verificati su 27 nella proiezione locale. Restano aperti i tre pacchetti di luglio e Q10.

[Contratto aggiornato](../architecture/packages/AP-014-Scientific-Observation-Catalog-and-Search.md#dichiarazione-storica-del-31-agosto-2026) e [prova di promozione e ripristino](evidence/BKL-050-AUGUST-MIGRATION-2026-12-31.json). La prova locale usa il pacchetto della PR #1373 e i nuovi controlli. Restano identici gli altri undici file, inclusi i dati normalizzati correnti. Il secondo tentativo conserva lo stesso commit. Il ripristino ricostruisce esattamente l'albero iniziale. La regressione considera 207 RAW, di cui 186 integri e 21 ancora difformi in luglio (Q3-RAW-01).

## Ricalcolo automatico dopo la PR #1374

Il commit Analytics a8c272f5e ha aggiornato il riferimento e la data nelle metriche del 31 agosto. Il controllo PDF verifica entrambi gli hash. La dashboard conta 6.997 immagini salvate, comprese 6.301 Snapshot di tre notti fuori dalle 27 sessioni dello storico. Il controllo verifica separatamente finestre dei manifest, conteggi e identità delle notti del 18 e 26 ottobre e del 7 novembre. Restano 696 immagini nello storico dei target per le 27 sessioni e 697 pose completate, inclusa la posa di 600 secondi salvata oltre la finestra del 13 ottobre. Il test copre 21 indicatori e cinque alterazioni intenzionali. Nessuna modifica alle sorgenti.


## Riscontro delle esposizioni nei log NINA

PR #1377 integrata e verificata su Pages. Q3 e Q8. Riscontrate 6.997 righe di esposizione nei 27 log NINA di origine e verificati 31 gruppi di riepilogo. Q3-RAW-01 e Q10 aperte.

Il confronto precedente fra CSV e dashboard poteva accettare lo stesso errore replicato in più tabelle. Ora il test test-bkl050-dashboard-kpis.py verifica anche la riga di salvataggio, il percorso dichiarato nel manifest, il nome del file, l'ora locale con offset, il tipo di fotogramma, il binning, il guadagno, l'offset, la durata e il nome del target. Verifica conteggi, secondi e orari estremi di ciascun gruppo in target-summary.csv. La prova sul sito generato viene eseguita nel workflow Immersive portal validation.

[Esito aggregato](evidence/BKL-050-NINA-TRACE-2026-12-31.json). Tutte le 696 LIGHT e le 6.301 SNAPSHOT esportate hanno un riscontro. Il test intercetta cinque alterazioni di percorso, riga, immagine, ora e durata oltre alle cinque della dashboard. Non apre le immagini, non prova la completezza degli eventi esportati e non certifica l'integrità binaria dei RAW. La simulazione di recupero dei 21 file di luglio ha superato ripristino e rifiuto del candidato errato nel laboratorio isolato sulla stessa revisione.


## Completezza dei salvataggi NINA

PR #1379 integrata e verificata su Pages. Q3 e Q8. Verificati 7.887 salvataggi su 46 log NINA. Tutte le 890 esclusioni sono spiegate. Q3-RAW-01 e Q10 aperte.

La PR #1379 risaliva dalle righe esportate ai 27 log di origine. La verifica inversa parte dai 46 log disponibili, inclusi i 19 senza righe esportate. Su 7.887 eventi con marcatore di salvataggio, 480 cadono fuori dalla finestra del manifest (inizio incluso, fine esclusa). Altri 410 sono file FITS temporanei nella directory NINA di PlateSolver con nome tecnico, classificati dal produttore come nomi non validi per il catalogo. I restanti 6.997 eventi sono presenti una sola volta nel CSV.

[Conteggi e test](evidence/BKL-050-NINA-COVERAGE-2026-12-31.json). Eseguire python .github/scripts/test-bkl050-dashboard-kpis.py. Il confronto con target-metrics-quality.json verifica anche i conteggi nulli per errori e duplicati. Tre prove aggiuntive intercettano omissione, duplicato e riga senza evento. Un nuovo formato o una nuova causa di esclusione richiedono riesame. La verifica riguarda i salvataggi registrati nei log disponibili. Non prova la presenza fisica delle immagini o la completezza dell'acquisizione a monte.


## Verifica meteo del 1 gennaio 2027

Su base 831264eda5c9fd1b55d849482280126f78769f16 il catalogo Pages coincide con le 288 notti ricostruite in memoria, di cui 33 da CSV. Ultima notte 28 dicembre 2026. La notte del 15 dicembre resta esclusa per la sentinella 999. Il confronto con Pages e la disponibilità delle misure sono indipendenti.

Il preflight riusa il generatore senza scrivere il catalogo. Il rilievo `weather_source_gap` segnala le omissioni per sentinella e resta aperto per il 15 dicembre anche se il JSON storico cambia o scompare. Acquisire il CSV originale e ripetere recupero e verifica prima di riesaminare Q3-WX-01. Nessuna modifica alle misure o alla distribuzione Android.

Superati 12 test del preflight e la suite meteo Python e PowerShell, incluse quarantena, ripristino e verifica delle date.


## Identificazione delle notti meteo, 1 gennaio 2027

Q3 e Q8. Difetto di validazione riprodotto in laboratorio su 508570dcf. Un CSV del 14 agosto 2026 con nome e sessione coerenti poteva prevalere sul JSON anche se collocato in un altro mese, in un altro anno, sotto una cartella aggiuntiva, in un mese senza zero iniziale o senza anno e mese. Una seconda chiave con anno in cifre arabo-indiane duplicava la notte.

Il generatore richiede il percorso relativo anno/mese/sessione/raw/weather sotto data/sessions, con anno e mese ricavati dalla data iniziale. I nomi dei riepiloghi richiedono otto cifre ASCII. La suite test-bkl050-night-weather.py rifiuta i sei casi, conserva il catalogo precedente e verifica il ritorno al JSON valido. Superati anche i 12 test di test-bkl050-preflight.py.

Nessun caso nel catalogo reale. Confronto prima e dopo e con Pages su 288 notti, 33 da CSV. SHA-256 del JSON pubblicato 44ffd114d4a1c37b2fc19a07dd7b453d58bb9d19efe822a4e637a5ce5ca6efb2. Il controllo del percorso non attesta la provenienza dei campioni. Per Q3-WX-01 manca ancora il CSV del 15 dicembre 2026. Nessun intervento su EAGLE, Android o archivi.


## Simulazione dei pacchetti di luglio, 1 gennaio 2027

Su 0558b51a6, una copia temporanea dei manifest, dei RAW e dei riepiloghi meteo riproduce la proiezione pubblica. Il test locale completo usa projectCatalogPackages sul catalogo scientifico e collect_nights sullo stesso albero di prova.

| Stato della copia | Pacchetti verificati | File verificati nel catalogo |
| --- | --- | --- |
| Iniziale, identico a Pages | 24/27 | 149/170 |
| CRLF ricostruiti per i 21 file dei tre pacchetti di luglio | 27/27 | 170/170 |
| Dopo il ripristino | 24/27 | 149/170 |

I 24 record estranei a luglio restano identici. Le 288 notti non cambiano, inclusa l'assenza del 15 dicembre 2026 dal catalogo. I 170 file appartengono al sottoinsieme del catalogo. Il controllo Git copre tutti i 207 RAW.

La regressione CI con python .github/scripts/test-bkl050-july-recovery.py isola le tre sessioni del 14, 15 e 16 luglio. Verifica prima 0/21, poi 21/21. Cambiando un byte a parità di lunghezza ottiene 20/21 e solo il pacchetto interessato resta incompleto. Il ripristino riproduce la proiezione iniziale e i tre riepiloghi meteo.

I byte derivati non attestano la provenienza. La baseline storica intercetta ancora le 21 modifiche simulate. Q3-RAW-01 resta aperto in attesa della decisione Owner sulla correzione degli archivi e sulla baseline.


## Campione orario del Planner, 2 gennaio 2027

Q3-F9-HOUR-01. [Risultati sui tre motori](evidence/BKL-050-PLANNER-HOUR-2027-01-02.json){tabindex="0"}. Difetto riprodotto nella build locale di 854f05ed2 con la proiezione del 1 gennaio e orologio simulato. Superata la metà tra le 16 e le 17 locali, la scheda aperta conservava le 16 e nuvolosità 0%, quella appena aperta mostrava le 17 e 19%. Il confronto del JSON interrompeva il refresh prima del calcolo del campione.

Alla verifica periodica, al ritorno sulla pagina o alla ripresa, il Planner confronta i tempi con una singola lettura dell'orologio. A parità di distanza mantiene il primo campione. Se la proiezione rimane identica e cambia il campione, aggiorna soltanto il contenuto del riquadro meteo. Restano invariati intervallo di cinque minuti, graduatoria, filtri, scadenze e vincoli di sola lettura. Il campione rappresenta una previsione, non una misura in tempo reale.

Su Chrome, Firefox e WebKit test-bkl050-planner-hour.cjs confronta due schede prima e dopo il punto medio, controlla il focus, la selezione, la permanenza dei risultati e la pausa con ripresa. Per proiezioni tardive il test può spostare la pubblicazione nella sola copia di prova. Superato anche test-immersive-planner-refresh.cjs con scadenza, ripristino e codifica non valida. Le prove non certificano la disponibilità continuativa del fornitore.


## Pausa durante il cambio di campione, 2 gennaio 2027

Q3-F9-PAUSE-01. [Prove con risposte ritardate](evidence/BKL-050-PLANNER-PAUSE-2027-01-02.json){tabindex="0"}. Nella PR #1447 il percorso per aggiornare il solo campione orario precedeva il controllo della pausa. A parità di previsione, passando il punto medio tra due ore, una risposta richiesta prima della pausa poteva modificare il riquadro dopo il comando. Se la ripresa era immediata la stessa risposta anticipava quella nuova.

Il Planner controlla pausa, ripresa in attesa e presenza del pannello prima di aggiornare sia il singolo campione sia il pannello completo. La scadenza continua a rimuovere i dati anche in pausa. Nessuna modifica alle previsioni, alle soglie o alla graduatoria.

In Chrome, Firefox e WebKit, test-bkl050-planner-hour.cjs trattiene la risposta fino alla pausa e controlla che il campione rimanga invariato. Nel secondo scenario trattiene anche la nuova richiesta e verifica che solo la seconda risposta aggiorni il campione. Sulla build precedente il secondo errore viene isolato saltando la prima asserzione fallita. Sulla candidata entrambe le verifiche sono attive. Superati anche i controlli di scadenza e ripristino in test-immersive-planner-refresh.cjs con orologio simulato.


## Disponibilità del Planner, 2 gennaio 2027

[Controllo programmato](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/53260471554) delle 06:30 UTC terminato con NO_FRESH_ICON2I_RUN. Alle 06:39 UTC l'indice pubblico MeteoHub rispondeva HTTP 200 con ultimo run del 1 gennaio alle 12 UTC, oltre le 18 ore ammesse. La proiezione pubblicata, generata alle 05:26 UTC, coincideva con il repository. Chrome mostrava zero risultati correnti. Nessuna modifica alle fonti, ai limiti temporali o alla Safety Authority.

Q5-F9-STATUS-01, Minor. [Prove del cambio di stato](evidence/BKL-050-F9-AVAILABILITY-2027-01-02.json){tabindex="0"}. Il pannello segnalava il problema, ma la regione di stato comunicava soltanto la frequenza dei controlli. Ora comunica anche la disponibilità della previsione, mantiene la pausa e non riscrive il messaggio a ogni controllo invariato.

Eseguire test-immersive-planner-refresh.cjs con DSG_TEST_BASE_URL locale e DSG_ENGINE per ciascun motore. La prova usa un orologio controllato e dati in memoria. La ripresa automatica dopo la scadenza è una simulazione, non un riscontro di nuova pubblicazione del fornitore. Rollback con revert congiunto di consumer, versione, precaricamento e test, rigenerazione roadmap e build strict.


## Controllo pubblico del Planner, 2 gennaio 2027

[Prova diretta su Pages](evidence/BKL-050-F9-MONITOR-2027-01-02.json){tabindex="0"}. Alle 08:40 UTC del 2 gennaio il modello inizializzato il 1 gennaio alle 12 UTC aveva superato il limite di 18 ore. La risposta HTTP del Planner era valida. Il pannello indicava previsione indisponibile, senza risultati correnti o campione orario, e lo stato del cielo era sconosciuto.

Il workflow BKL-050 dopo la pubblicazione verifica ora anche la risposta F9 ricevuta dalla pagina. Il controllo viene eseguito solo dopo il successo dei passi precedenti. Nessuna modifica a frequenza, trigger, permessi, criteri meteo o Safety Authority.

- current richiede identità e provenienza attese, coerenza temporale, pannello corrente, stato disponibile e campione orario più vicino. Se durante il caricamento cambia l'ora più vicina sono accettati entrambi gli estremi.
- expired_hidden richiede superamento delle 18 ore oppure fine della finestra notturna, motivo coerente e rimozione dei risultati. GitHub emette un avviso. Il controllo superato attesta la gestione della scadenza, non la disponibilità del servizio meteo.
- check_failed blocca il controllo per errore di richiesta, lettura, contratto o discordanza con la pagina. Ispezionare il workflow e ripetere la verifica. Un log storico privo della misura non dimostra lo stato del Planner.

Eseguire node .github/scripts/audit-bkl050-planner.cjs per Pages. Con --test e DSG_TEST_BASE_URL su loopback il browser verifica il caso corrente, la scadenza del modello e il limite esclusivo della notte. Dieci controlli negativi includono risultati residui, cielo ancora valorizzato, ora errata e dati futuri. Il lettore dello storico in modalità --feeds conserva la misura e rifiuta esiti temporalmente contraddittori. Non verifica il merito scientifico della previsione. Rollback con rimozione dei passi e dei test associati, mantenendo la lettura delle evidenze storiche.


## Copertura oraria del Planner, 2 gennaio 2027

Q3-F9-COVERAGE-01. Il [refresh delle 09:24 UTC](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/53278039962) si interrompe con CURRENT_NIGHT_NOT_COVERED. Rispetto alle precedenti mancate forniture, il modello delle 00 UTC del 2 gennaio era presente. La [lettura degli intervalli CLCT](evidence/BKL-050-F9-COVERAGE-2027-01-02.json){tabindex="0"} documenta un salto da 840 a 960 minuti. Manca la copertura nuvolosa delle 15 UTC, prima delle 16 ore richieste. Questo basta a impedire la pubblicazione. Le altre sei serie sono simulate complete nella riproduzione, senza conclusioni sulla loro copertura reale.

Per ricostruire il campione sono stati letti i primi 256 byte di ciascun messaggio con HTTP Range, avanzando della lunghezza GRIB2 dichiarata fino a fine file. Per i 68 messaggi CLCT il modello di prodotto 4.0 usa minuti. Non sono stati conservati GRIB. La riproduzione offline somma le scadenze in minuti a runUtc e passa i tempi a coverage_report con le altre serie costruite da night_instants.

Lacuna diagnostica Minor. Prima del cambiamento il log indicava solo la causa generale. Ora in caso di intersezione insufficiente o notte incompleta la riga F9_COVERAGE riporta identificativo del modello, motivo, finestra UTC, conteggi e ore mancanti per le sette variabili. Nessuna coordinata, misura o informazione sul punto di griglia. La procedura rilancia lo stesso errore e non pubblica dati incompleti. Nessuna interpolazione o modifica delle soglie. Il controllo pubblicato della PR #1470 ha confermato expired_hidden alle 09:40 UTC.

Test con python .github/scripts/test_observation_planner_f9.py e node .github/scripts/test-observation-planner-f9-consumer.mjs. Verificati entrambi gli errori in acquisizioni simulate, lacune simultanee e confini della notte. Ripristino con revert congiunto del riepilogo e dei test associati, mantenendo le evidenze storiche.


Il [refresh delle 11:23 UTC](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/53290498892) ha verificato la diagnostica della PR #1473 in produzione. Per il modello 2027010200 mancano alle 15 UTC tutte e sette le variabili, compresa TOT_PREC. Restano 15 ore comuni sulle 16 richieste. La procedura ha respinto la proiezione con CURRENT_NIGHT_NOT_COVERED. Questo riscontro integra la precedente simulazione CLCT e non dimostra un errore nei valori di pioggia pubblicati.

## Pioggia oraria del Planner, 2 gennaio 2027

Q3-F9-RAIN-01, Major per la pianificazione advisory. [Sei confronti sintetici](evidence/BKL-050-F9-RAIN-2027-01-02.json){tabindex="0"} contro il commit 1e62d657f. La riduzione calcolava la differenza tra gli ultimi due accumuli disponibili nell'intersezione di tutte le variabili. Se mancava una misura di nuvolosità alle 14 UTC, alle 15 poteva attribuire 1,25 mm a un'ora da 0,25 mm. Se la prima ora comune era quella delle 15, lo zero iniziale poteva ammettere un'ora piovosa. La diagnosi riguarda dati sintetici. Nessuna prova che una proiezione pubblicata abbia subito questo errore.

La riduzione usa TOT_PREC alle due estremità esatte dell'ora anche quando un'altra variabile manca all'inizio. Se manca l'accumulo iniziale, il valore numerico zero con precipitationUncertain attivo indica pioggia indeterminata e rende l'ora non eleggibile. Si conserva anche il controllo di regressione tra campioni comuni separati da lacune. Nessuna interpolazione, variazione delle soglie o modifica alla Safety Authority. La correzione opera sulle nuove acquisizioni. Le proiezioni storiche restano invariate.

Ripetere python .github/scripts/test_observation_planner_f9.py e node .github/scripts/test-observation-planner-f9-consumer.mjs. I casi verificano l'assenza del riferimento, la presenza di pioggia, gli intervalli asciutti e i limiti di precisione. In caso di regressione sospendere l'uso dei risultati interessati e riesaminare il calcolo prima di ripristinare il codice precedente.
