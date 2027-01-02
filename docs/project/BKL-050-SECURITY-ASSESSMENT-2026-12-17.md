# BKL-050 Q2 — sicurezza e disponibilità del portale

Data 17 dicembre 2026. Assessment in sola lettura del sito pubblico e del repository. La configurazione Pages ottenuta con `gh api repos/maininimassimo-bit/digital-stargate-manual/pages` indica pubblico, build workflow, HTTPS enforced. La richiesta HTTP alla home termina con HTTPS 200 e HSTS max-age=31556952. Il campione precedente di quattro pagine HTML risultava HTTP 200: 182–510 ms elapsed. I valori sono istantanei, senza SLA, misure periodiche o uptime storico attestato.

| Controllo | Evidenza | Disposizione |
|---|---|---|
| HTTPS e redirect | Enforce HTTPS=true e redirect osservato | PASS campionato |
| HSTS | Header max-age=31556952 osservato | PASS campionato |
| CSP | Assente nel campione HTML | Valutare inventario risorse e compatibilità prima di una policy; CSP in meta non consente frame-ancestors |
| X-Frame-Options | Assente | Mitigazione header richiede controllo del livello HTTP; qualificare embedding autorizzato |
| X-Content-Type-Options | Assente | Verificare MIME e livello HTTP |
| Referrer-Policy | Assente | Valutare policy HTML compatibile con flussi e servizi esterni; non equipararla ad header |
| robots.txt | 404 alla radice origin e al sottopercorso progetto | Q7: assenza di direttiva osservata, verificare sitemap e indicizzazione effettiva |
| Dipendenze | pip-audit 2.10.1: 25 dipendenze risolte, 0 vulnerabilita note, 0 skip | PASS per il campione risolto; ripetere sul lock effettivo CI |

Fonti tecniche consultate il 17/12/2026: [GitHub Pages HTTPS](https://docs.github.com/en/pages/getting-started-with-github-pages/securing-your-github-pages-site-with-https), [MDN CSP frame-ancestors](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/frame-ancestors), [MDN referrer meta](https://developer.mozilla.org/en-US/docs/Web/HTML/Reference/Elements/meta/name/referrer). Nessuna modifica DNS, Pages settings, relay, runtime o policy attivata. Il controllo finale dovrà ripetersi sui percorsi e servizi della baseline integrata.

Audit riproducibile con `python -m pip_audit -r requirements.txt --format json --output <report.json>` usando pip-audit 2.10.1 in un ambiente isolato. [Inventario delle versioni risolte e risultati](evidence/BKL-050-BUILD-DEPENDENCIES-2026-12-17.json). La risoluzione Windows locale delle specifiche non fissate può differire dalla CI Linux e non contiene i runtime scientifici separati o gli asset JavaScript vendorizzati.

## Sesto incremento candidato — mitigazioni compatibili con hosting statico

Inventario della build precedente: nessun elemento base o embed, un object senza destinazione dovuto all'esempio Markdown `array<object>` renderizzato come markup per errore; corretto come codice, senza modifica del modello scientifico. Nessun uso attivo rilevato nei sorgenti JS campionati. Candidato Material: meta CSP `base-uri 'none'; object-src 'none'` e meta referrer `strict-origin-when-cross-origin`, limitati alle pagine generate e senza restrizioni aggiuntive per script/connessioni o cambi a runtime. Le tre pagine statiche indipendenti analytics/dashboard.html, operations/lte-manciano-2026-12-17/Mappa-BTS-Manciano.html e scientific-transients-lab/index.html restano fuori dal template e dal gate, conservate. [MDN base-uri](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Content-Security-Policy/base-uri), [MDN referrer](https://developer.mozilla.org/en-US/docs/Web/HTTP/Reference/Headers/Referrer-Policy). La policy meta è una mitigazione parziale del documento, non aggiunge header HTTP o protezione anti-framing; CSP completa, nosniff e framing richiedono le rispettive verifiche e autorità infrastrutturali.

Test su build completa: 1048 HTML generati, esclusioni esplicite 3, 0 conflitti con base/object/embed e copertura policy 100% del campione generato. [Evidenza](evidence/BKL-050-SECURITY-COVERAGE-2026-12-17.json). Due origini loopback: quattro pagine prioritarie, violazioni CSP attese base-uri e object-src, base URI non mutata, nessuna richiesta object, referrer same-origin conserva percorso e cross-origin omette percorso. 4/4 PASS. [Evidenza browser](evidence/BKL-050-SECURITY-POLICY-2026-12-17.json). Gate CI statico e browser predisposti; nessun provider live invocato, nessuna policy lato server modificata. Verificare sito pubblico dopo merge e regressioni applicabili.

## Disponibilità e cronologia deploy

`python .github/scripts/audit-bkl050-availability.py --output <file.jsonl>` registra campioni GET pubblici, UTC, stato, presenza contenuto, HTTPS e header, durata elapsed. Primo campione aggiuntivo 17/12/2026 16:54 UTC: 4/4 risposte 200, marker presente, HSTS presente, 214–429 ms. [Evidenza](evidence/BKL-050-AVAILABILITY-SAMPLE-2026-12-17.json). Cronologia delle ultime 30 esecuzioni del workflow deploy Pages (16/12 18:24–17/12 16:53 UTC): 29 SUCCESS e 1 in corso durante la raccolta. [Evidenza](evidence/BKL-050-PAGES-HISTORY-SAMPLE-2026-12-17.json). Il risultato misura la pipeline e il campione pubblico, non uptime continuo del portale. Ripetere campioni nel tempo e riconciliare gli osservatori indipendenti se disponibili con gli opportuni gate.

## Q2-SKY-01, 18 dicembre 2026

La prova Chrome con richieste esterne limitate ha ricondotto il rifiuto non gestito al logger di avvio Aladin. La chiamata è stata bloccata prima della trasmissione durante il test. La libreria include URL della pagina e opzioni di avvio. Con log disabilitato nessun tentativo verso log.py e nessun errore non gestito osservato. Visore SIN e otto risposte JPEG riuscite. Restano richieste di metadati a mirror esterni, bloccate e gestite nella prova. [Evidenza](evidence/BKL-050-SKY-PRIVACY-2026-12-18.json).

## Q2, campionamento del 18 dicembre 2026

Alle 22:16 UTC quattro GET pubblici hanno restituito HTTP 200 con identificatore del portale. Home 344 ms, status 238 ms, roadmap 232 ms e analytics 210 ms. Tempi inclusivi di trasferimento. I tre campioni del 17 e 18 dicembre non misurano la disponibilità continua. [Campioni e inventario](evidence/BKL-050-FRAGMENTS-2026-12-18.json).

## Q2-HTTP-01, 19 dicembre 2026

Difetto di copertura. Anche 404.html, richiesto esplicitamente, risponde con HTTP 200 e contiene il marchio. Il nuovo controllo richiede HTTP 200 senza redirect, URL esatto, MIME HTML, UTF-8, marchio, canonical univoco atteso, identificatore della pagina, H1, chiusura HTML e lunghezza coerente se dichiarata. Limite 2.000.000 byte. Header di sicurezza rilevati separatamente. La verifica riguarda la risposta statica, non i dati aggiornati da JavaScript.

Eseguire `python .github/scripts/test-bkl050-availability.py site` dopo la build strict. Quattro pagine corrette accettate, 12 sostituzioni respinte, controllati anche 404 con stato 200, troncamento, dimensione eccessiva, tipo errato, cambio URL, errore HTTP, UTF-8 invalido e timeout. La simulazione di errore verifica che il rapporto contenga anche le richieste successive.

Per il sito pubblico eseguire `python .github/scripts/audit-bkl050-availability.py --strict --output samples.jsonl`. Il workflow BKL-050 published observation consistency registra nei log le quattro risposte dopo deploy riuscito o avvio manuale su main. Non è un monitor continuo. [Quattro campioni pubblici conformi](evidence/BKL-050-PAGE-IDENTITY-2026-12-19.json).


## Identificazione del contenuto, incremento 123

Ultime 30 esecuzioni di bkl050-published-consistency.yml fino al run 50597854830. Dal 19 dicembre 22:29 al 20 dicembre 07:44 UTC, 27 rapporti con quattro GET ciascuno, 108 risposte HTTP 200 con HSTS e identita statica corretta secondo la versione 1.1. Tempi da 36 a 523 ms, trasferimento incluso. Tre esecuzioni saltate escluse. Campioni puntuali dopo deploy, nessuna stima di uptime. Per riprodurre, usare gh run view ID --log con gli ID in [evidenza](evidence/BKL-050-AVAILABILITY-HEADINGS-2026-12-20.json) e leggere le righe del rapporto Public static HTML GET in ordine di percorso.

La versione 1.1 accettava anche un H1 vuoto. La 1.2 richiede un solo titolo chiuso con testo previsto, normalizzando spazi, br e simbolo finale del permalink. Eseguire python .github/scripts/test-bkl050-availability.py site dopo la build. Respinti 24 casi aggiuntivi su quattro pagine con canonical e identificatore corretti. Un campione separato con --strict ha confermato i quattro titoli pubblici. La prova statica non valuta visibilita CSS o dati dinamici.


## Tempi di risposta e copertura delle osservazioni

Incremento 150 del 21 dicembre 2026. Per le 41 esecuzioni create il 20 dicembre fra le 09:00 e le 23:05 UTC, 37 rapporti e quattro esecuzioni saltate. Le 148 richieste GET hanno restituito HTTP 200, URL atteso, documento HTML completo con titolo, identificatore e canonical corretti. HSTS presente su tutte le risposte. Nessuna risposta ha fornito Content-Security-Policy o Referrer-Policy negli header HTTP. Le direttive nel markup sono valutate separatamente.

| Pagina | Campioni | Mediana (ms) | Percentile 95 (ms) | Massimo (ms) |
|---|---:|---:|---:|---:|
| Home | 37 | 136 | 230 | 266 |
| Stato | 37 | 133 | 296 | 296 |
| Roadmap | 37 | 113 | 274 | 290 |
| Analytics | 37 | 119 | 290 | 291 |

Le misure comprendono rete, trasferimento e verifica statica dal runner GitHub. Il percentile 95 corrisponde al valore in posizione 36 su 37 in ordine crescente. Prima osservazione alle 09:29 UTC e ultima alle 23:02 UTC. Fra le 10:31 e le 11:29 UTC mancano osservazioni per circa 57 minuti e 38 secondi. Questi intervalli fra campioni successivi ai deploy non permettono di stimare uptime, disservizi o tempi di rendering.

[Serie con tempi UTC, durate e ID delle esecuzioni](evidence/BKL-050-OBSERVATION-HISTORY-2026-12-21.json). Gli array ms e utc seguono route_order. Per riprodurre da un checkout con GitHub CLI e accesso ai log ancora disponibili, eseguire il comando seguente con destinazione esterna alle evidenze storiche.

```text
python .github/scripts/bkl050-observation-history.py --created 2026-12-20T09:00:00Z..2026-12-20T23:05:00Z --output history.json
```

La raccolta si interrompe con rapporti mancanti, ambigui o incompleti, riesecuzioni, campioni falliti o elenco potenzialmente troncato. Verificare separatamente tali esiti. La CI esegue soltanto le prove offline con python .github/scripts/test-bkl050-observation-history.py.


## Risposte delle risorse JSON

Il [controllo del 18 dicembre alle 10:30 UTC](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/50276399153) ha ricevuto HTTP 503 per data/home-session-summary.json. La [riga 17 della revisione eseguita](https://github.com/maininimassimo-bit/digital-stargate-manual/blob/d5fea1421637b046129a8ef960c367fb9ed5b61a/.github/scripts/test-immersive-latest-consistency.cjs#L17) associa lo stato alla risorsa. Alle 10:38 UTC il [controllo successivo](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/50277808646) ha verificato 27 sessioni. Durata e causa del 503 restano sconosciute. Il [fallimento delle 12:04 UTC](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/50291324334) riguarda la lettura del DOM. Nessun errore HTTP si deduce da questo secondo evento.

Questi eventi sono separati dai 148 GET HTML del 20 dicembre. Il nuovo controllo registra percorso, ora UTC, stato HTTP se disponibile, esito e durata di ogni GET inclusa la lettura JSON. Le tre richieste sono indipendenti e senza tentativi aggiuntivi. La verifica fallisce anche se una sola risorsa fallisce. [Prove locali e campione pubblico](evidence/BKL-050-FEED-OBSERVATIONS-2026-12-21.json).


## Campioni HTML e JSON del 21 dicembre

[Rapporti e tempi per richiesta](evidence/BKL-050-FEED-HISTORY-2026-12-21.json). Delle 45 esecuzioni create tra le 00:00 e le 08:36 UTC, 37 completate con successo e 8 saltate. Le quattro pagine HTML hanno superato 148 verifiche di identità con HTTP 200. Gli otto rapporti precedenti alla [PR #889](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/889) non sono conteggiati per il JSON. I 29 successivi riportano 87 risposte HTTP 200 con esito positivo di lettura.

| Risorsa JSON | GET | Mediana ms | P95 ms | Massimo ms |
| --- | ---: | ---: | ---: | ---: |
| Ultima osservazione | 29 | 441 | 518 | 583 |
| Catalogo scientifico | 29 | 122 | 171 | 274 |
| Riepilogo sessioni | 29 | 89 | 241 | 272 |

Il tempo include trasferimento e lettura JSON. Le richieste sono sequenziali e l'ultima osservazione viene richiesta per prima. Il confronto non isola il tempo del server. P95 calcolato con rango superiore. Intervallo massimo JSON 1.672,655 secondi. I campioni non dimostrano continuità del servizio e non escludono errori tra pubblicazioni. Il 503 del 18 dicembre resta documentato.

Riproduzione con accesso in lettura ai log GitHub Actions, finché disponibili. Gli intervalli filtrano la creazione delle esecuzioni, quindi l'ultima misura può essere successiva al limite.

~~~sh
python .github/scripts/bkl050-observation-history.py --created 2026-12-21T00:00:00Z..2026-12-21T01:39:57Z --output early.json
python .github/scripts/bkl050-observation-history.py --feeds --created 2026-12-21T01:39:58Z..2026-12-21T08:36:00Z --output history.json
~~~

Con --feeds una terna mancante, duplicata, fuori ordine o con esito negativo blocca la ricostruzione. Le finestre sono contigue e i 45 identificativi coincidono con l'inventario complessivo.


## Riepilogo sessioni del 21 dicembre

Alle 13:39:43 UTC il [controllo successivo alla pubblicazione](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/50812226479) ha rilevato HTTP 503 su data/home-session-summary.json. Le altre due risorse JSON hanno risposto con 200. La [verifica separata](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/50813433699) ha ottenuto 200 alle 13:41:31 UTC e ha completato il confronto. Il primo fallimento resta registrato. Durata e causa non determinate. L'evento si colloca dopo la finestra delle 87 osservazioni JSON pubblicate in precedenza.


## Storico con errori delle risorse JSON

[Misure e identificativi](evidence/BKL-050-FEED-INCIDENTS-2026-12-21.json). Tra le 08:36:01 e le 14:15:00 UTC del 21 dicembre sono state create 20 esecuzioni. Tre saltate, 16 riuscite e una fallita. La finestra riguarda la creazione, quindi comprende misure successive al limite. Quattro pagine HTML hanno superato 17 controlli ciascuna. Delle 51 richieste JSON, 50 sono riuscite e una ha restituito HTTP 503 sul riepilogo. La stessa esecuzione conserva quattro verifiche HTML e due richieste JSON riuscite. Le mediane dei soli GET JSON riusciti sono 444 ms per l'ultima osservazione, 116 ms per il catalogo e 68 ms per il riepilogo.

Insieme alla finestra precedente si contano 216 verifiche HTML e 138 richieste JSON, di cui 137 riuscite. I campioni non consentono stime di disponibilità continua. Il riepilogo ha risposto 200 alle 13:29:38 UTC, 503 alle 13:39:43 e 200 alle 13:41:31. La durata del disservizio rimane sconosciuta.

~~~sh
python .github/scripts/bkl050-observation-history.py --created 2026-12-21T08:36:01Z..2026-12-21T14:15:00Z --feeds --feed-incidents --output history.json
~~~

Con log disponibili, il comando salva il rapporto e termina con codice 1 per il 503. Solo la combinazione --feeds --feed-incidents accetta nel rapporto le terne complete con errori coerenti con il risultato del workflow. I tempi aggregati riguardano le richieste riuscite. I campioni falliti restano identificati per esecuzione, percorso, ora, stato, esito e durata. Esecuzioni ambigue, mancanti delle quattro verifiche HTML valide o con errori non spiegati dai GET JSON richiedono analisi separata. Il controllo ordinario resta invariato. Eseguire python .github/scripts/test-bkl050-observation-history.py per le prove offline.


## Storico con errori delle pagine HTML

[Quattro rapporti completi](evidence/BKL-050-HTML-INCIDENTS-2026-12-21.json) per le esecuzioni create fra le 14:15:01 e le 15:02:30 UTC. Il [controllo delle 15:00](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/50828388836) ha ottenuto HTTP 503 sulla home in 88 ms. Stato, roadmap, analytics e le tre risorse JSON hanno risposto 200. La home aveva risposto 200 alle 14:37:51 e ha risposto di nuovo 200 nella [verifica separata delle 15:02:29](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/50828679093). Non si conoscono durata, diffusione o causa dell'errore.

Nella finestra 15 controlli HTML riusciti su 16 e 12 richieste JSON riuscite su 12. Nelle finestre del 21 dicembre fino alle 15:02:30, 231 controlli HTML riusciti su 232 e 149 risposte JSON valide su 150. Si tratta di campioni successivi alle pubblicazioni o richiesti manualmente. Il secondo 503 riguarda la home, il primo il riepilogo delle sessioni. Nessuna stima di disponibilità continua.

~~~sh
python .github/scripts/bkl050-observation-history.py --created 2026-12-21T14:15:01Z..2026-12-21T15:02:30Z --feeds --feed-incidents --html-incidents --output history.json
~~~

Con i log disponibili il comando registra il rapporto ed esce con codice 1. La modalità aggiuntiva distingue errori HTTP espliciti e risposte 200 che falliscono i controlli di identità. Per queste ultime elenca le verifiche fallite. Le statistiche di latenza e degli header includono solo le misure valide. Rapporti ambigui, errori privi di stato HTTP o risultati incompatibili con la conclusione del workflow richiedono esame separato. Le verifiche ordinarie rimangono rigorose. Sei test offline con python .github/scripts/test-bkl050-observation-history.py.


## Diagnostica delle risposte HTTP

Il 21 dicembre alle 15:57 UTC le quattro pagine HTML e i tre feed JSON hanno risposto con 200. [Campione pubblico](evidence/BKL-050-HTTP-DIAGNOSTICS-2026-12-21.json). Il campione non misura la disponibilità continua e non spiega i due precedenti 503.

Per ogni risposta i controlli registrano X-Cache come HIT, MISS, altro o assente, Age e Retry-After come secondi da una a nove cifre e la sola presenza di Via e X-GitHub-Request-Id. Date HTTP e valori non numerici restano nulli. Lo storico conserva questi campi in ordine di percorso quando presenti. Le quattro esecuzioni del precedente rapporto HTML producono lo stesso risultato con uscita 1.

Test locali in .github/scripts con test-bkl050-availability.py sul sito generato, test-bkl050-observe-feeds.cjs su loopback e sette test in test-bkl050-observation-history.py. Verificati 503 simulati, esclusione dei valori privati e rifiuto di diagnostica senza risposta. Al prossimo incidente confrontare le risposte per percorso e orario prima di attribuire una causa.


## Timeout e letture interrotte nello storico HTML

Q2 e Q8, 22 dicembre. Un timeout simulato privo di status interrompeva la ricostruzione con KeyError e impediva di conservare anche le altre osservazioni. La sonda registra ora lo stato e la diagnostica filtrata prima di leggere il corpo. Lo storico distingue richiesta senza stato registrato (request_error), lettura interrotta dopo HTTP 200 (read_error) e decodifica fallita (decode_error). Nei log precedenti, anche una lettura interrotta poteva essere priva di stato. Un valore nullo nello storico non prova che il server non abbia risposto.

Con --html-incidents il rapporto viene scritto prima di uscire con errore. Si accettano solo forme e classi di errore previste, senza messaggi di eccezione. I tempi e le statistiche degli header includono soltanto i successi. In assenza di successi la sintesi del percorso rimane nulla. Una riga ambigua o in contrasto con il risultato del workflow interrompe la ricostruzione.

Eseguire python .github/scripts/test-bkl050-availability.py SITE e python .github/scripts/test-bkl050-observation-history.py. La prova integrata produce in sequenza una lettura interrotta, un timeout, byte UTF-8 invalidi e una pagina valida. Otto test dello storico compreso il rifiuto di errori con campi estranei.

[Storico dei campioni](evidence/BKL-050-HTTP-HISTORY-2026-12-22.json). Per le esecuzioni create fra 00:00 e 03:21 UTC del 22 dicembre, otto completate con successo e tre saltate. Riuscite 32 richieste HTML e 24 JSON. Nessuna stima di disponibilità continua o dei tempi del browser. Per ripetere sullo stesso intervallo usare il comando seguente.

~~~sh
python .github/scripts/bkl050-observation-history.py --created 2026-12-22T00:00:00Z..2026-12-22T03:21:00Z --output history.json --feeds --feed-incidents --html-incidents
~~~


## Corpo dei feed JSON

Il 22 dicembre lo storico in modalità --feeds --feed-incidents distingue read_error e decode_error con stato 200. Conserva le altre osservazioni ed esce con errore. Entrambi gli esiti sono esclusi dalle statistiche positive. Otto test in test-bkl050-observation-history.py, con rifiuto delle combinazioni incoerenti e verifica della scrittura del rapporto. [Prova di decodifica](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md#decodifica-dei-feed-pubblicati).


## Identificazione delle risposte JSON

Il 22 dicembre il controllo dei feed distingue gli oggetti JSON privi della struttura prevista dal percorso. Lo storico conserva invalid_shape con stato 200 e lo esclude dalle statistiche positive. Verificata anche la scrittura del rapporto prima dell'uscita con errore in modalità incidenti. [Contratti dei tre feed](BKL-050-DYNAMIC-DATA-ASSESSMENT-2026-12-17.md#identificazione-dei-tre-feed).


## Campione del 22 dicembre fino alle 1137 UTC

[Esiti e identificativi](evidence/BKL-050-HTTP-SAMPLE-2026-12-22-1137.json). Le 43 esecuzioni create fra le 00:00 e le 11:37 UTC comprendono 35 successi, sette esecuzioni saltate e un errore. Le 36 esecuzioni con letture includono il campione precedente della stessa giornata. Non sommare i totali. Risultano 143 letture HTML valide su 144 e 108 letture JSON valide su 108. HSTS presente nelle 143 risposte HTML valide, CSP e Referrer-Policy assenti come header. Le direttive HTML sono distinte.

| Percorso | Letture valide | Mediana ms | P95 ms |
|---|---:|---:|---:|
| Home | 36 | 152 | 437 |
| Stato | 36 | 127 | 189 |
| Roadmap | 35 | 126 | 190 |
| Analytics | 36 | 113 | 165 |
| Ultima osservazione | 36 | 433 | 559 |
| Catalogo sessioni | 36 | 111,5 | 177 |
| Riepilogo home | 36 | 57 | 112 |

Roadmap in UTC con [200 alle 04:18:24](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/50970693851), [503 alle 04:32:47](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/50972782216) e [200 alle 04:39:36](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/50973796526). Le altre sei risorse erano valide nella stessa esecuzione. Il 503 presenta cache MISS e Retry-After 0. La causa resta indeterminata. Distanza massima fra campioni validi circa 36 minuti e 27 secondi. Le latenze riguardano le letture valide, senza stima di uptime o durata del guasto.

~~~text
python .github/scripts/bkl050-observation-history.py --created 2026-12-22T00:00:00Z..2026-12-22T11:37:00Z --output history.json --feeds --feed-incidents --html-incidents
~~~

Lo storico scrive il rapporto ed esce con codice 1 per il 503. Il riepilogo pubblicato conserva gli identificativi e i dettagli della sola esecuzione fallita.


## Diagnostica del confronto PDF

Il 22 dicembre il confronto distingue richiesta fallita, errore di lettura, stato HTTP, tipo MIME, lunghezza invalida o discordante, corpo troppo grande, firma iniziale PDF assente e copia diversa. Le risposte con Content-Length ripetuto o associato a Transfer-Encoding sono respinte. La lettura resta limitata alla dimensione attesa più un byte. Un esito negativo non identifica da solo la causa del guasto. [Prove sui documenti](BKL-050-PDF-ASSESSMENT-2026-12-17.md#verifica-della-lunghezza-http-dei-pdf).


## Campioni dopo il 503 della roadmap

Il [nuovo intervallo](evidence/BKL-050-HTTP-SAMPLE-2026-12-23-0203.json) comprende le esecuzioni create dal 22 dicembre alle 11:37:01 UTC al 23 dicembre alle 02:03 UTC. Delle 62 esecuzioni, 17 sono state saltate e 45 hanno prodotto misure. Tutte le 180 richieste HTML e le 135 JSON hanno restituito 200 e superato i controlli di contenuto. I 45 campioni della roadmap hanno un tempo mediano di 188 ms e un 95° percentile di 334 ms. HSTS presente nelle 180 risposte HTML. Nessuna espone CSP o Referrer-Policy nelle intestazioni HTTP. Il controllo non considera le direttive nel markup.

I 105 identificativi dei due intervalli sono distinti. Sommando soltanto il [campione delle 11:37](evidence/BKL-050-HTTP-SAMPLE-2026-12-22-1137.json) e il nuovo intervallo risultano 323 verifiche HTML riuscite su 324 e 243 JSON su 243. Resta il 503 del 22 dicembre. Nel nuovo intervallo il divario massimo fra letture di una stessa risorsa supera 63 minuti. Non si ricava una percentuale di disponibilità continua.

Per riprodurre le misure eseguire dalla radice con GitHub CLI autenticato e confrontare aggregati e identificativi. Il riepilogo conserva gli identificativi senza replicare le singole diagnostiche.

~~~text
python .github/scripts/bkl050-observation-history.py --created 2026-12-22T11:37:01Z..2026-12-23T02:03:00Z --feeds --feed-incidents --html-incidents --output history.json
~~~


## Storico dei controlli sulle ricevute

La serie with_transfer_v1 richiede quattro osservazioni JSON ordinate. I log precedenti ne conservano tre. Il rapporto con --feeds mantiene le tre colonne storiche e aggiunge transfer solo per le letture effettive della nuova serie. Una riga mancante, duplicata o con versione discordante rende la serie non valida. Lo storico non attribuisce successi retroattivi.

Usare --feeds --feed-incidents --html-incidents per conservare i dettagli anche in caso di errore. Un esito projection_mismatch indica una risposta JSON decodificabile con stato HTTP 200 ma diversa dalla versione attesa. Il rapporto di incidente viene salvato con uscita 1. Verificare con python .github/scripts/test-bkl050-observation-history.py. La lettura dello storico 51255824320 ha restituito le tre osservazioni previste.


## Date del catalogo nel monitor

Il 23 dicembre il controllo sintetico accettava una sessione dal 29 febbraio al 1 marzo 2024 con observationDate al 1 marzo. Il portale richiede il primo giorno. Difetto Minor nel monitor del singolo feed. Il confronto separato con il catalogo di rilascio resta attivo.

Eseguire node .github/scripts/test-bkl050-observe-feeds.cjs con Playwright. Ogni sessione deve riportare la data iniziale, anche dopo la prima riga. Una data diversa o mancante produce invalid_shape sul catalogo. Le ricevute continuano a essere controllate. Il riepilogo ridotto non contiene questa data. Il test locale test-immersive-latest-consistency.cjs ha confermato 27 sessioni nei tre motori. Dopo una connessione interrotta sul server locale alla prima esecuzione, la ripetizione si conclude senza errori.

Per riprodurre lo [storico precedente alla modifica](evidence/BKL-050-CATALOG-DATE-MONITOR-2026-12-23.json) eseguire python .github/scripts/bkl050-observation-history.py --created 2026-12-23T02:05:00Z..2026-12-23T09:00:00Z --feeds --feed-incidents --html-incidents --output history.json. Su 23 esecuzioni, due saltate e 21 riuscite. Le quattro pagine totalizzano 84 letture riuscite, le tre fonti JSON 63 e le ricevute altre 10. Gli intervalli tra controlli superano in alcuni casi 35 minuti. Nessuna deduzione di disponibilità continua o validazione retroattiva delle date.


## Diagnostica delle ricevute nello storico

Il 23 dicembre la ricostruzione dello storico validava e poi scartava la diagnostica HTTP delle ricevute. Difetto Minor del report. Ora runs[].transfer.diagnostics conserva, se disponibili, lo stato della cache, età e attesa in secondi e due indicatori di presenza. Non salva intestazioni grezze o identificativi. Restano invariate le tre colonne storiche e la gestione delle serie precedenti.

Eseguire python .github/scripts/test-bkl050-observation-history.py. La nuova asserzione fallisce prima della correzione. Dopo la modifica passano otto test, inclusi i casi di diagnostica assente, errore 503, proiezione discordante e campo non autorizzato.

Per ricostruire il [campione del 23 dicembre](evidence/BKL-050-TRANSFER-DIAGNOSTICS-2026-12-23.json) eseguire python .github/scripts/bkl050-observation-history.py --created 2026-12-23T09:00:01Z..2026-12-23T15:40:00Z --feeds --feed-incidents --html-incidents --output history.json. Su 21 esecuzioni, due saltate e 19 riuscite. Le quattro pagine HTML e le quattro fonti JSON hanno restituito ciascuna 19 risposte valide. Le 19 letture delle ricevute riportano MISS. Rimuovendo solo la nuova diagnostica, il JSON coincide con quello ricostruito prima della modifica. L'intervallo massimo fra campioni della stessa risorsa supera 34 minuti. I campioni non dimostrano continuità del servizio.

HSTS presente in tutte le 76 risposte HTML. Nessuna riportava Content-Security-Policy o Referrer-Policy nelle intestazioni HTTP. Il controllo riguarda la risposta del server, separatamente dalle direttive nei metadati HTML.


## Lacuna di osservazione del 23 dicembre

Nella finestra di creazione dei workflow dalle 15:40:01 alle 23:59:59 UTC del 23 dicembre 2026 risultano 30 esecuzioni. Le 23 riuscite hanno prodotto 92 letture HTML e 92 JSON valide con HTTP 200. Sei esecuzioni saltate e una annullata non contribuiscono alle letture. Nessun nuovo 503 nei campioni acquisiti. Tra le letture delle ricevute delle 20:03:02 e 20:49:31 UTC intercorrono circa 46 minuti e 29 secondi. La disponibilità continua resta indeterminata.

Nell'[esecuzione 51431466747](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/51431466747) l'installazione del browser risulta annullata. Entrambe le fasi di osservazione sono state saltate. Il nuovo parametro `--record-gaps` conserva la lacuna solo dopo aver verificato identificativo, tentativo, job ed esiti dei passaggi tramite GitHub. I casi parziali o ambigui richiedono ispezione. Senza il parametro una cancellazione interrompe la ricostruzione.

Per riprodurre il rapporto eseguire `python .github/scripts/bkl050-observation-history.py --created 2026-12-23T15:40:01Z..2026-12-23T23:59:59Z --feeds --feed-incidents --html-incidents --record-gaps --output history.json`. Il comando salva il rapporto e restituisce codice 1 per la lacuna. Eseguire `python .github/scripts/test-bkl050-observation-history.py` per i nove test offline. Nessuna modifica alle sonde o alla frequenza di esecuzione.

[Evidenze](evidence/BKL-050-OBSERVATION-GAP-2026-12-24.json)


## Letture HTML prima del browser

Dal 24 dicembre 2026 il workflow di verifica dopo il deploy controlla le quattro pagine HTML prima di installare Chromium. Se una pagina fallisce, il job mantiene l'errore. Se la ricostruzione e l'installazione riescono, esegue comunque il confronto dei JSON e dei dati visualizzati. Restano invariati i permessi di sola lettura, il limite di dieci minuti e le condizioni di avvio.

Con `--record-gaps` una cancellazione durante l'installazione permette di recuperare le quattro letture HTML già completate, anche in presenza di un 503. Il rapporto conserva la lacuna JSON e il comando segnala errore. Un log HTML incompleto, un esito discordante o la presenza inattesa di misure JSON richiedono ispezione. Un annullamento precedente alle letture non produce misure.

Verifiche locali con `python .github/scripts/test-bkl050-analytics-dispatch.py` e `python .github/scripts/test-bkl050-observation-history.py`. Superati il controllo del workflow e dieci test offline. La ricostruzione delle 30 esecuzioni del 23 dicembre coincide con il rapporto precedente. Le quattro pagine hanno risposto con HTTP 200 nella prova diretta. Cancellazione ed errore 503 nel nuovo ordine sono casi sintetici. Nessuna stima di disponibilità continua.

[Evidenze](evidence/BKL-050-EARLY-HTML-2026-12-24.json)


## Incidente sullo script delle osservazioni

Il 24 dicembre alle 12:36 UTC, dopo quattro risposte HTML e quattro JSON valide, [il controllo 51586195061](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/51586195061) ha ricevuto HTTP 503 per latest-observation.js. La verifica si fermava prima di observatory-status.js e dei controlli a video. Il [controllo separato 51586430905](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/51586430905) sullo stesso commit ha avuto esito positivo. La causa del 503 rimane sconosciuta. Il campione non misura la durata del disservizio.

Difetto Minor nel rapporto storico. La versione precedente interrompeva la ricostruzione senza salvare le misure valide. Il nuovo lettore riconosce la firma della precedente asserzione HTTP, registra solo il guasto dimostrato e conserva la distinzione tra fallimento, successo e controllo saltato. [Rapporto e verifica indipendente](evidence/BKL-050-SCRIPT-INCIDENT-2026-12-24.json).

Per riprodurre il caso eseguire dalla radice con GitHub CLI e accesso ai log disponibili

~~~text
python .github/scripts/bkl050-observation-history.py --created 2026-12-24T12:30:00Z..2026-12-24T12:39:59Z --output ../incident.json --feeds --feed-incidents --html-incidents --record-gaps
~~~

Esito atteso 1 dopo il salvataggio del rapporto. Per le nuove esecuzioni, dopo la verifica delle proiezioni, il controllo effettua una sola richiesta per ciascuno dei tre script e confronta le impronte del testo UTF-8 normalizzando CRLF. Registra stato, durata e dati diagnostici limitati, senza contenuti delle risposte o identificativi. Se una richiesta fallisce prosegue con le altre due risorse e segnala errore prima delle verifiche a video. Non dedurre misure mancanti dai log storici. Restano bloccanti le incongruenze tra esito del workflow e misure.

Test offline con node .github/scripts/test-bkl050-observe-feeds.cjs e python .github/scripts/test-bkl050-observation-history.py. Sei scenari per gli script e dodici test dello storico. La prova indipendente con Chrome ha confermato le tre impronte e i valori renderizzati in home e Stato.


## Timeout della home e disponibilità al 27 dicembre 2026

Q2-HOME-01, Minor, causa aperta. Nel [controllo 51662026170](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/51662026170) del 24 dicembre alle 20:34 UTC il browser non ha trovato visibile il riepilogo pronto entro 30 secondi. Quattro controlli HTML, quattro JSON e tre script erano riusciti. Il [controllo successivo](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/51670203796) ha superato la prova. Mancano dati sulle richieste della pagina durante il timeout. Il 503 precedente su latest-observation.js rimane un incidente distinto.

Nell'intervallo UTC indicato sotto, 142 esecuzioni registrate, 8 saltate, 133 riuscite e una fallita. Esiti validi per 536 letture HTML, 536 JSON incluse le ricevute e 399 script. Il controllo 51590708013 precede la serie strutturata degli script. Campioni associati ai workflow, senza stima di disponibilità continua.

~~~text
python .github/scripts/bkl050-observation-history.py --created 2026-12-24T12:40:00Z..2026-12-27T17:30:00Z --output ../history-home.json --feeds --feed-incidents --html-incidents --record-gaps
~~~

Esito atteso 1 dopo il salvataggio del rapporto con browser_incident. La classificazione richiede la traccia del timeout del selettore specifico, esito fallito e serie valide complete. Errori sconosciuti richiedono ispezione. Test offline con python .github/scripts/test-bkl050-observation-history.py e node .github/scripts/test-bkl050-home-requests.cjs.

In caso di errore nella navigazione iniziale o attesa del riepilogo, test-immersive-latest-consistency.cjs registra BKL050_HOME_REQUESTS nel log del job. Per quattro percorsi fissi della stessa origine riporta conteggi di richieste, risposte, eventi requestfailed e ultimo stato HTTP. Gli eventi possono sovrapporsi. Nessun contenuto, parametro o tentativo aggiuntivo. Il rapporto storico conserva solo fase e soglia del timeout. Su copia locale restituire 503 per data/roadmap.json. Chrome ha segnalato 503 per la roadmap, 200 per i due JSON scientifici e timeout invariato. La prova pubblica indipendente su home e Stato ha superato i controlli. La simulazione non attribuisce una causa all'incidente.


## Q2-HOME-01, ricorrenza del 30 dicembre 2026

Il [primo tentativo](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/52794354528/attempts/1) su 164c362f0 termina dopo 30 secondi senza riepilogo visibile pronto. Nessuna richiesta roadmap osservata. Per il riepilogo sessioni una risposta HTTP 200 e un evento requestfailed. Per latest due risposte, ultimo stato 200 e un evento requestfailed. Lo script homepage-effects risponde 200. Il [secondo tentativo](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/52794354528/attempts/2) e Chrome locale verificano 27 sessioni e campo 1,5 gradi. Il monitor originale non osservava dsg-enterprise-core.js. Causa aperta.

Una risposta 503 simulata sul modulo principale riproduce l'assenza di richieste roadmap e il mancato caricamento del riepilogo. I contatori delle risposte dei dati scientifici possono differire. Il pulsante precedente ripeteva le letture senza ripristinare il modulo. Quando mancano le funzioni necessarie, il riepilogo ora evita le letture, mostra lo stato indisponibile e propone Ricarica pagina. Solo l'attivazione esplicita ricarica la pagina. Con modulo presente il comando Aggiorna riepilogo resta disponibile per gli errori dei dati.

Eseguire node .github/scripts/test-home-snapshot.cjs con Playwright. La nuova prova fallisce sulla versione precedente. Chrome, Edge, Firefox e WebKit superano il caso 503 locale con recupero via Invio. Firefox registra lo stato 503 senza requestfailed. In Chrome sulla home pubblicata con sostituzione locale dello script candidato, recupero riuscito sia con 503 sia con 200 a corpo vuoto sul modulo principale. Prove simulate, nessuna modifica alle risposte del server.

Il monitor osserva ora anche il quinto percorso fisso javascripts/dsg-enterprise-core.js. BKL050_HOME_STATE registra presenza del riepilogo, stato consentito, caricamento, comando di ricarica e presenza del lettore JSON, oppure null se la pagina non risponde alla valutazione. Nessun contenuto di pagina, parametro URL o messaggio grezzo nel nuovo record. Timeout ed esito fallito restano invariati. Al prossimo incidente confrontare stato e contatori prima di attribuire la causa.


## Q2-HOME-01, controllo del modulo principale del 31 dicembre 2026

[Intervallo, esecuzioni e prova locale](evidence/BKL-050-CORE-PROBE-2026-12-31.json). La lista delle ultime 100 esecuzioni fino alla 52908233898 riporta 93 successi e sette esclusioni. Il successo 52794354528 comprende il secondo tentativo dopo il timeout. Per evitare di mascherarlo, il confronto successivo considera solo le 44 esecuzioni create dal 30 dicembre alle 16:51:37 UTC al 31 dicembre alle 05:24:08 UTC. Tre saltate e 41 riuscite al primo tentativo, con 164 letture HTML, 164 JSON e 123 script verificati nei log. Nessun nuovo timeout nel campione. La causa precedente rimane aperta. Le letture dipendono dalle pubblicazioni e non misurano la disponibilità continua.

Il browser osservava già le richieste a dsg-enterprise-core.js. Ora il controllo preliminare confronta anche il contenuto del modulo con il checkout, come quarto script dopo homepage-effects.js, latest-observation.js e observatory-status.js. La prova locale su Pages ha verificato i quattro contenuti e il riepilogo. La richiesta preliminare separata non garantisce il successo della successiva richiesta del browser.

Le quattro righe riportano la serie with_core_v1. Il lettore dello storico conserva le terne precedenti senza marcatore e respinge gruppi misti, incompleti o sconosciuti. Una simulazione HTTP 503 sul quarto script produce un incidente nel rapporto. Eseguire i test test-bkl050-observe-feeds.cjs e test-bkl050-observation-history.py in .github/scripts. Per ricostruire il campione usare il comando seguente con GitHub CLI autenticato.

~~~text
python .github/scripts/bkl050-observation-history.py --created 2026-12-30T16:51:37Z..2026-12-31T05:24:08Z --output ../history.json --feeds --feed-incidents --html-incidents --record-gaps
~~~


## Tentativi distinti del monitor, 31 dicembre 2026

La modalità facoltativa --include-attempts legge lo storico senza rilanciare workflow. Il comportamento predefinito continua a rifiutare serie con riesecuzioni. Per le riesecuzioni si controllano identificativo, commit, evento, numero progressivo, esito e intervalli dei job compare. I campioni devono appartenere al relativo intervallo. Un recupero positivo richiede anche il riscontro del browser. I casi incompleti o ambigui richiedono ispezione separata.

[Giustificativi dei due tentativi e conteggi](evidence/BKL-050-ATTEMPTS-2026-12-31.json). Sullo stesso commit 164c362f0 il [primo tentativo](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/52794354528/attempts/1) registra un timeout di 30 s del riepilogo, il [secondo](https://github.com/maininimassimo-bit/digital-stargate-manual/actions/runs/52794354528/attempts/2) riesce. La finestra include anche le 44 esecuzioni del controllo precedente. Su 45 esecuzioni, 41 successi al primo tentativo, tre saltate e un errore. Le statistiche delle letture comprendono 42 primi tentativi misurati. Il recupero rimane separato. Nessuna deduzione sulla disponibilità continua.

Per ripetere con GitHub CLI autenticato, il comando seguente scrive il rapporto ed esce con codice 1 per l'incidente Q2-HOME-01. La causa resta aperta.

~~~text
python .github/scripts/bkl050-observation-history.py --created 2026-12-30T16:42:33Z..2026-12-31T05:24:08Z --output ../history-attempts.json --feeds --feed-incidents --html-incidents --record-gaps --include-attempts
~~~


## Monitoraggio del 31 dicembre dopo il primo campione

Dalle 05:24:09 alle 15:39:44 UTC, 30 esecuzioni riuscite al primo tentativo e quattro saltate. Nessun secondo tentativo. Risultano 120 letture HTML, 120 JSON inclusi i trasferimenti e 117 letture JavaScript riuscite. Le prime tre esecuzioni misurate includono tre script e le successive 27 includono anche il core. Un controllo diretto separato ha verificato HTTP 200 e identità di home, Status, Roadmap e Analytics. Il campione non risolve la causa del timeout storico Q2-HOME-01 e non dimostra continuità del servizio.

~~~text
python .github/scripts/bkl050-observation-history.py --created 2026-12-31T05:24:09Z..2026-12-31T15:39:44Z --output ../history-31.json --feeds --feed-incidents --html-incidents --record-gaps --include-attempts
~~~


## Monitoraggio tra il 31 dicembre e il 1 gennaio

PR #1387 integrata e verificata su Pages. Q2 e Q8. Cento letture riuscite per ciascuna categoria HTML, JSON e JavaScript. Riepilogo per script con esclusione dei retry. Q2-HOME-01 e Q10 aperte.

[Esiti aggregati e identificativi delle esecuzioni](evidence/BKL-050-OBSERVATION-2027-01-01.json). Nella finestra di creazione dei workflow dal 31 dicembre 2026 alle 15:39:45 UTC al 1 gennaio 2027 alle 00:07:23 UTC risultano 25 esecuzioni riuscite al primo tentativo e due saltate. Le 300 richieste osservate hanno avuto esito positivo. La distanza massima tra due campioni riusciti della home supera 49 minuti. Non si deduce disponibilità continua.

Il percentile 95 dei tempi di lettura degli script in millisecondi vale 239 per homepage-effects, 144 per latest-observation, 160 per observatory-status e 147 per dsg-enterprise-core. Le 100 risposte HTML espongono HSTS. Nessuna espone Content-Security-Policy o Referrer-Policy come intestazione HTTP. Le policy nel documento sono distinte.

Il riepilogo per script considera i primi tentativi riusciti o falliti. Un file non osservato viene contato separatamente. Un errore storico senza tempi resta tra i fallimenti senza influire sulle latenze. I 15 test includono duplicati, serie parziali e retry. Rimuovendo la nuova sezione dal rapporto completo si ottiene lo stesso oggetto JSON della prova precedente.

~~~text
python .github/scripts/test-bkl050-observation-history.py
python .github/scripts/bkl050-observation-history.py --created 2026-12-31T15:39:45Z..2027-01-01T00:07:23Z --output ../history328.json --feeds --feed-incidents --html-incidents --record-gaps --include-attempts
~~~


## Q2-HOME-01, trasferimenti del browser

PR #1388 integrata e verificata su Pages. Q2 e Q8. Il monitor della home distingue gli errori prima e dopo gli header e i trasferimenti completati. Q2-HOME-01 e Q10 aperte.

Sulla revisione 64a2b3cb9 il monitor conservava i conteggi e solo l'ultimo stato HTTP per risorsa. Con due richieste allo stesso URL non era possibile stabilire quale risposta fosse stata interrotta. Il monitor associa ora gli eventi alla singola richiesta, mantenendo i contatori precedenti. Al timeout BKL050_HOME_REQUESTS riporta le fasi in ordine di avvio. requested e headers indicano richieste ancora senza evento terminale alla fine della misura. finished indica completamento di rete, indipendentemente dallo stato HTTP e dalla correttezza del contenuto. Gli errori sono distinti prima e dopo gli header. Si conservano solo codici di errore ammessi o unclassified, senza stringhe arbitrarie, parametri o corpi.

Prova locale Chrome con due risposte HTTP 200 da un server su loopback. La prima invia un corpo incompleto di lunghezza dichiarata 32 byte. Il monitor registra failed_after_headers con ERR_CONTENT_LENGTH_MISMATCH. La seconda consegna tutti i 32 byte e risulta finished. Il test sintetico verifica anche richieste sovrapposte, risposta 503, interruzione prima degli header e rimozione degli osservatori. Le prove sono incluse nel workflow Immersive portal validation.

~~~text
node .github/scripts/test-bkl050-home-requests.cjs
node .github/scripts/test-bkl050-home-transport.cjs
node .github/scripts/test-home-snapshot.cjs
~~~

Il controllo separato della home pubblicata ha confermato il campo di 1,5 gradi e i valori della sessione del 16 ottobre. Il caso locale dimostra la distinzione tra due esiti possibili. La causa del timeout storico resta indeterminata.


## Sei pagine pubbliche, 2 gennaio 2027

[Due serie di richieste GET](evidence/BKL-050-SIX-HTML-2027-01-02.json){tabindex="0"}. Il controllo successivo alla pubblicazione copriva Home, Status, Roadmap e Analytics. Ora include Mission Control e Observation Planner. In entrambe le serie tutte e sei le pagine rispondono HTTP 200 senza redirect, con tipo HTML, marcatore, URL canonico, identificatore di pagina, titolo principale e documento completo verificati. Tempi da 241 a 435 ms nella prima serie e da 97 a 141 ms nella seconda. I tempi includono rete e scaricamento. Gli header restano osservazioni separate. Il campione non misura la disponibilità continua né il funzionamento dei dati dinamici. Resta aperto Q2-HOME-01.

Eseguire python .github/scripts/audit-bkl050-availability.py --strict --output FILE. Il workflow conserva i trigger e i controlli JSON esistenti. I rapporti nuovi dichiarano sei percorsi e il lettore rifiuta elenchi parziali, duplicati o fuori ordine. Nei periodi misti il riepilogo conserva l'ordine per singola esecuzione e conta solo le osservazioni effettive per pagina. Le serie storiche a quattro percorsi restano invariate.

Verifiche con test-bkl050-availability.py sulla build locale, test-bkl050-observation-history.py e test-bkl050-analytics-dispatch.py. Inclusi scambio delle pagine, interruzione del trasferimento, riepilogo misto, cancellazione e discordanza tra nome del controllo e numero di pagine in caso di cancellazione. Per il rollback conservare il lettore compatibile con entrambi i formati e ripristinare insieme sonda, nome del passo e relativi test.
