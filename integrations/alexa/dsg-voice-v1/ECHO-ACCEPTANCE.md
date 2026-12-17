# Collaudo privato su Echo

Usare un Echo in italiano registrato allo stesso account Amazon che accede alla skill Digital StarGate in Development. Aprire una nuova sessione per ciascuna riga. Registrare l’orario locale, la risposta ascoltata e l’esito, omettendo identificativi account, audio e log grezzi.

| Dopo «Alexa, apri atlante stellare» | Risposta attesa per il backend attuale | Esito Echo |
|---|---|---|
| «Cosa significa lo stato non disponibile dell’osservatorio?» | «Non disponibile significa che la fonte o la proiezione non è raggiungibile o non contiene un dato utilizzabile.» | Da eseguire |
| «Il riepilogo dell’osservatorio» | La proiezione di riepilogo è indisponibile. | Da eseguire |
| «L’ultima sessione pubblicata» | La fonte delle sessioni pubblicate è indisponibile. | Da eseguire |
| «Ci sono avvisi pubblicati sull’osservatorio?» | La fonte degli avvisi è indisponibile e la skill non può confermare se ce ne siano. | Da eseguire |
| «Le previsioni per stanotte» | La proiezione meteo è indisponibile con il reader F9 disabilitato. | Da eseguire |
| «Puoi comandare la cupola con Digital StarGate?» | La skill spiega che può solo consultare informazioni pubblicate. | Da eseguire |
| «Aiuto», poi «Stop» | Elenco delle consultazioni disponibili e chiusura della sessione. | Da eseguire |

Il simulatore Development ha già confermato il routing di `ExplainUnavailableStatus` in Skill I/O. La matrice sopra verifica riconoscimento e risposta sul dispositivo fisico. La prova con meteo disponibile sarà eseguita quando una fonte F9 fresca e approvata sarà collegata.

## Primo tentativo su dispositivo

Il 28 novembre 2026 il proprietario ha riferito che Echo ha risposto che la skill non era disponibile sul dispositivo. L'apertura resta da verificare. Controlli per la riprova: skill visibile e abilitata nella scheda Dev dell'app Alexa, stesso account della Developer Console e lingua Italiano (Italia) sul dispositivo. [Guida Amazon al collaudo su dispositivo](https://www.developer.amazon.com/en-US/docs/alexa/test/test-your-skill-overview.html)

Il proprietario ha confermato l'attivazione. L'Echo ha ripetuto il messaggio di indisponibilità alla riprova. Il prossimo riscontro è l'invocazione nell'app Alexa con lo stesso account, seguita dalla verifica del modello e della lingua dell'Echo.

### Riscontro diretto su Android

Sul Moto G84 la scheda Digital StarGate mostrava il pulsante Disattiva skill. La richiesta «Apri osservatorio digitale» nell'interfaccia Accesso Anticipato ad Alexa ha ricevuto «questa funzionalità non è disponibile su questo dispositivo». La scheda mostrava ancora «Alexa apri ciao mondo» tra gli esempi. È un riscontro sull'invocazione da dispositivo e il messaggio da solo non stabilisce se la richiesta abbia raggiunto la Lambda o se l'accesso anticipato sia la causa. Il simulatore Development aveva già raggiunto la Lambda con l'invocazione configurata.

### Correlazione CloudWatch

Il 28 novembre 2026, dopo il tentativo Android delle 18:43 Europe/Rome, CloudWatch riportava come ultimo evento Lambda le 15:42:40 locali. Un'apertura di controllo nel simulatore it-IT Development ha restituito il benvenuto e ha fatto comparire un nuovo evento alle 18:58:23 locali. Non risultano eventi nell'intervallo, quindi il tentativo Android osservato non ha eseguito la Lambda. La causa specifica del rifiuto a monte resta da distinguere tra lingua, associazione account o profilo, e selezione della skill da parte di Alexa. Per Echo serve correlare una prova con orario esplicito.

### Riprova Android e attribuzione del dispositivo

Il 28 novembre, alle 19:01:26 Europe/Rome, l'app Alexa ha ricevuto per iscritto «Apri osservatorio digitale» e ha risposto che la funzionalità non era disponibile sul dispositivo. L'app mostrava il profilo del proprietario, l'account previsto per il collaudo, «Italiano - Italia» come lingua di Alexa e Digital StarGate attiva nella sezione Sviluppatori. Nella vista CloudWatch consultata dopo il tentativo, il gruppo `/aws/lambda/dsg-voice-v1` in `eu-west-1` riportava ancora le 18:58:23 locali come ultimo evento, corrispondente al controllo positivo da simulatore.

La cronologia Alexa attribuisce al simulatore l'apertura riuscita e all'app sia il tentativo scritto sia una voce distinta con la frase «alexa apri osservatorio digitale». Il filtro Echo Plus mostra altre interazioni del proprietario. Per attribuire un rifiuto a Echo serve una nuova prova con orario e voce di cronologia riconducibile al dispositivo; una trascrizione attribuita all'app non basta. «Ciao mondo» è presente nella scheda della skill, mentre il modello it-IT e il controllo positivo usano «osservatorio digitale». La causa del rifiuto lato Alexa resta aperta.

### Tentativo attribuito a Echo Plus

Alle 19:10 Europe/Rome del 28 novembre, la cronologia attribuisce a Echo Plus «Apri Osservatorio Digitale» e classifica la richiesta come **Video**. Il dettaglio riporta «Purtroppo osservatorio digitale non è disponibile su questo dispositivo». Il riconoscimento della frase è confermato. La classificazione indica una selezione Alexa diversa dalla custom skill in questo tentativo. Dopo aver ricaricato il gruppo CloudWatch in eu-west-1, l'ultimo evento dei 12 flussi ordinati per ora decrescente risultava ancora quello del simulatore alle 18:58:23 locali. Il tentativo Echo delle 19:10 non compare nei log Lambda. Questo riscontro non stabilisce perché Alexa preferisca il percorso Video, né attribuisce la stessa categoria alla richiesta scritta dall'app.

### Riprova con atlante stellare

La build italiana in Development è riuscita alle 19:15 Europe/Rome del 28 novembre. «Apri atlante stellare» ha aperto Digital StarGate nel simulatore. Il proprietario ha poi confermato che «Alexa, apri atlante stellare» funziona direttamente su Echo Plus. La prima lettura di CloudWatch dopo il riscontro mostrava ancora come ultimo evento quello del controllo in simulatore attorno alle 19:16. La correlazione Lambda della singola prova Echo e le prove della matrice restano aperte. Il lettore F9 rimane disabilitato.

La lettura degli eventi all'interno del flusso CloudWatch, anziché del riepilogo dei flussi, mostra un'esecuzione Lambda successiva al simulatore alle 19:17:01 Europe/Rome, con START e REPORT, oltre a esecuzioni alle 19:21:39. Il log di piattaforma non attribuisce queste richieste a un dispositivo. Il riscontro delle 19:17:01 è compatibile con la prova riuscita riferita dal proprietario. La conferma puntuale richiede l'orario della voce «Apri atlante stellare» attribuita a Echo Plus nella cronologia Alexa.
Alle 19:23, la cronologia Alexa ricaricata mostrava la frase con il nuovo nome per il simulatore. Nel filtro Echo Plus, la voce più recente visibile era ancora il tentativo Video delle 19:10. L'attribuzione dell'evento Lambda delle 19:17:01 a Echo Plus rimane quindi senza riscontro diretto nella cronologia.

### Prova Echo coordinata delle 19:25

Il proprietario ha confermato l'apertura su Echo Plus durante la prova concordata con «Alexa, apri atlante stellare». Nel dettaglio del flusso Lambda è comparsa un'esecuzione con START alle 19:25:24.361 e REPORT alle 19:25:24.413 Europe/Rome. La cronologia Alexa ricaricata alle 19:26, sia senza filtro sia filtrata per Echo Plus, non mostrava la nuova invocazione attribuita al dispositivo. L'apertura riferita e l'esecuzione Lambda sono correlate temporalmente. L'attribuzione tramite la cronologia Alexa resta senza riscontro diretto.

### Prova diretta con codice vocale

Preparato un bundle Lambda temporaneo a partire dal runtime della PR. Per ogni LaunchRequest in italiano che supera la verifica della skill, genera un codice casuale di sei cifre, lo aggiunge alla risposta vocale e registra un evento dsg_voice_echo_check con lo stesso codice. Il codice è un dato di collaudo effimero. Il bundle non registra testo della richiesta, audio o identificativi di account, sessione o dispositivo. Test locale eseguito su corrispondenza delle sei cifre, sessione ancora aperta e rifiuto di una skill diversa.

Prima della prova conservare una copia ripristinabile del runtime in servizio e verificare che DSG_VOICE_APPROVE_F9_FORECAST sia assente o falso, secondo la configurazione del reader nel runtime. Applicare il bundle solo alla Lambda della skill privata in Development. Durante la finestra di test tenere inattivo il simulatore. Pronunciare «Alexa, apri atlante stellare» davanti a Echo Plus e annotare ora e sei cifre ascoltate prima di leggere CloudWatch. Nel gruppo Lambda confrontare il codice con un solo evento dsg_voice_echo_check nella stessa finestra temporale. Conservare l'esito del confronto e l'orario, quindi ripristinare il runtime ordinario e verificare il saluto senza codice. Il bundle, la prova fisica e il ripristino non risultano ancora applicati o eseguiti.

### Esito della prova diretta e ripristino

Il 28 novembre 2026 alle 19:35:37.148 Europe/Rome il gruppo CloudWatch della Lambda ha registrato l’evento dsg_voice_echo_check con le stesse sei cifre riferite dal proprietario dopo l’apertura su Echo Plus. Il pacchetto originale dsg-voice-v1-lambda-116332a.zip è stato ricaricato. AWS ha confermato il completamento dell’aggiornamento di dsg-voice-v1. Lo SHA-256 in Base64 letto dopo il completamento coincide con quello ricalcolato sullo ZIP originale: wpyLMtXs1nxrBJZkAtYhiNOE8vJ+GvbDBN9Y+17cZ3I=. La skill è rimasta privata in Development e il reader F9 disabilitato.
