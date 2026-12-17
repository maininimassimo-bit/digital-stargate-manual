# Atlante stellare · collaudo del catalogo italiano

Il 28 novembre 2026 la cronologia di Alexa Simulator ha mostrato queste tredici coppie di domanda e risposta con lingua Italian (IT) e test in Development. La prova riguarda la skill privata e usa il reader F9 in sola lettura. Il campione sotto verifica il riconoscimento delle domande e il testo restituito per ciascuna. L’aggiornamento Lambda del bundle dsg-voice-432.zip è stato verificato con il valore AWS CodeSha256 `0AnUSpqW5iV5d3ekZfM2VE3SLEy89KEYz5ACDdTFzSk=`.

| Argomento del catalogo | Domanda inviata | Risposta osservata |
|---|---|---|
| Visita e strumenti | dove si trova digital stargate | Non ho riconosciuto con certezza la domanda. Puoi ripeterla indicando lo strumento o l’argomento? |
| Visita e strumenti | dal manuale quali telescopi incontrerò nella visita | Il Celestron C8 XLT e lo Sky-Watcher Quattro 200P. Entrambi figurano nell’inventario. Per sapere quale ha prodotto una fotografia serve la documentazione di quella sessione. |
| Visita e strumenti, variante aggiuntiva | dal manuale a cosa serve la cupola | Non ho riconosciuto con certezza la domanda. Puoi ripeterla indicando lo strumento o l’argomento? |
| Oggetti del cielo | dal manuale come ritrovo andromeda nel catalogo | Cerca Messier 31, abbreviato M 31. È la galassia di Andromeda. |
| Oggetti del cielo | dal manuale la grande nebulosa di orione ha un numero | Sì. Nel catalogo compare come Messier 42, una nebulosa a emissione. |
| Portale scientifico | dal portale come cerco una parola in tutto il portale | Non ho capito. Puoi chiedermi aiuto. |
| Sessioni e dati | dal manuale cosa significa observing nel manuale | Non ho riconosciuto con certezza la domanda. Puoi ripeterla indicando lo strumento o l’argomento? |
| Sessioni e dati | dal manuale che cosa indica recovery | È il nome della fase in cui il sistema tenta un ripristino. Il termine da solo non ne indica l’esito. |
| Manuale e glossario | dal manuale perché cambiare una cosa alla volta | Se cambia un solo elemento, è più facile collegare il risultato a quella modifica e ricostruire la configurazione precedente. |
| Manuale e glossario | dal manuale perché si cerca l’ultimo evento riuscito | Aiuta a circoscrivere il momento in cui compare il sintomo. Si può così ricostruire che cosa funzionava subito prima. |
| Portale scientifico | dal manuale da dove comincio per esplorare digital stargate | Dalla Mappa del portale. La sezione Osservatorio e sessioni raccoglie stato, catalogo, report e galleria. Per capire gli strumenti di analisi, scegli Analytics. |
| Previsioni | dal manuale quanto vento è previsto | Non ho riconosciuto con certezza la domanda. Puoi ripeterla indicando lo strumento o l’argomento? |
| Previsioni | dal manuale quanto possono raggiungere le raffiche | Località Manciano (GR), Italia. Previsione da 28 novembre alle ore 22:00 CET a 29 novembre alle ore 08:00 CET ora locale. Raffica massima nei campioni disponibili, 69,5 chilometri orari, alle 00:00 CET. Fonte MeteoHub; autorità ItaliaMeteo e ARPAE, modello ICON due I, licenza CC BY quattro. Run inizializzato il 28 novembre alle ore 13:00 CET, dati recuperati il 28 novembre alle ore 15:49 CET. |

Le dodici prove previste coprono due domande per ciascuno dei sei argomenti. Otto hanno ricevuto una risposta pertinente e quattro una richiesta di riformulazione. La variante aggiuntiva sulla cupola ha ricevuto una richiesta di riformulazione, per un totale di otto risposte pertinenti e cinque richieste di riformulazione su tredici prove. Il dato sulle raffiche si riferisce all’intervallo e al run citati nella risposta.

Le pagine di riferimento per questo campione sono la [struttura della cupola](https://maininimassimo-bit.github.io/digital-stargate-manual/chapters/03-struttura-cupola/), i capitoli su [C8 XLT](https://maininimassimo-bit.github.io/digital-stargate-manual/chapters/08-c8-xlt/) e [Quattro 200P](https://maininimassimo-bit.github.io/digital-stargate-manual/chapters/09-quattro-200p/) e la [mappa del portale](https://maininimassimo-bit.github.io/digital-stargate-manual/portal-map/).

## Correzione del 29 novembre 2026

Il commit `dfc1180` corregge l’instradamento delle cinque formulazioni che il simulatore aveva chiesto di riformulare. AWS ha confermato l’hash del bundle Lambda `dsg-voice-432-fix5.zip`. Lo SHA-256 ricalcolato sullo ZIP è `009e41b66ebe3c1fab939cb054bbbee008d4e77861b26b7b84edd241be310ea7`.

Nel package locale il comando `node --test test/*.test.mjs` ha superato 27 prove su 27. Il modello italiano importato contiene 27 intent. La console Alexa ha salvato il modello senza errori e ha avviato la build in Development. La console ha poi confermato la build riuscita del modello it-IT con 27 intent. Il campo «Last successful build» riporta «11/29/2026 7:22 AM» nella forma visualizzata dalla console. Le cinque prove successive alla build sono riportate qui sotto. Il verbale del 28 novembre conserva gli esiti precedenti alla correzione. La skill resta privata e la lettura meteo usa la proiezione F9 in sola lettura.

### Risposte del simulatore italiano dopo la build

| Domanda inviata | Risposta osservata |
|---|---|
| dal manuale a cosa serve la cupola | A Manciano la copertura mobile protegge gli strumenti quando sono a riposo. Scorre sulle guide per lasciare al telescopio la vista del cielo. I sensori segnalano quando la copertura raggiunge le estremità della corsa. |
| dove si trova digital stargate | A Manciano, in provincia di Grosseto, presso l’agriturismo La Svolta. |
| dal portale come cerco una parola in tutto il portale | Usa la ricerca del portale. La mappa serve invece a sfogliare per argomento. |
| dal manuale cosa significa observing nel manuale | È il termine previsto dal manuale per una sequenza osservativa in corso. |
| dal manuale quanto vento è previsto | Il dato meteo non è aggiornato e non posso presentarlo come corrente. Fonte MeteoHub; autorità ItaliaMeteo e ARPAE, modello ICON due I, licenza CC BY quattro. Il run era inizializzato il 28 novembre alle ore 13:00 CET. I dati erano stati recuperati il 28 novembre alle ore 15:49 CET. |

Tutte e cinque le formulazioni hanno ricevuto una risposta pertinente nel simulatore it-IT in Development. La prova sul vento ha verificato il comportamento con proiezione F9 scaduta. Alexa ha comunicato fonte, ora del run e ora di recupero e ha omesso il valore corrente del vento.

### Verifica della freschezza F9 del 30 novembre 2026

Alle 17:54 CET la proiezione pubblicata riportava ancora il run del 28 novembre alle 13:00 CET e il recupero dati alle 15:49 CET dello stesso giorno. La finestra terminava il 29 novembre alle 08:00 CET. Il run schedulato del 30 novembre ha prodotto un artefatto, ma la pubblicazione è fallita durante il rebase per modifiche non inserite nell’indice Git. La risposta sui dati scaduti del 29 novembre resta l’ultimo esito verificato nel simulatore. La prova del vento con una proiezione fresca è in attesa di pubblicazione. Skill privata in Development, F9 in sola lettura. [Run GitHub Actions](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/46395124171)
La correzione della pubblicazione è nella [PR #658](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/658). I quattro test locali del publisher sono passati. La verifica nel simulatore richiede una proiezione fresca servita dal portale.
La PR #658 ha superato il quality gate ed è stata integrata su main il 30 novembre alle 18:04 CET (commit f813182). Alle 18:56 CET GitHub Actions non mostrava ancora un run F9 successivo al merge. La prova del vento con dati freschi resta aperta.
