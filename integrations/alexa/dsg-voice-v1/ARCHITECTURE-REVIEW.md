# DSG Voice V1 — architettura per review

La skill italiana è configurata in Alexa Development per l’uso del proprietario. Alexa invoca una Lambda dedicata in Europa. Il permesso AWS è vincolato all’ID della skill e il codice verifica l’ID anche nella richiesta. L’adapter seleziona risposte deterministiche e può leggere soltanto proiezioni approvate per l’uso vocale.

| Intent | Fonte e stato | Dati vocali ed esito quando manca la fonte |
|---|---|---|
| Riepilogo | Proiezione vocale mancante. AP-008 documenta il confine delle integrazioni esistenti. | Stato descrittivo e ora di aggiornamento dopo approvazione della fonte e della relativa soglia. Oggi risponde che la proiezione è indisponibile. |
| Ultima sessione | Catalogo scientifico pubblicato verificato come artefatto e candidato da valutare per una proiezione vocale dedicata. | Data, eventuale oggetto già pubblicato e fonte. Serve un criterio di aggiornamento verificabile. Oggi risponde che la fonte è indisponibile. |
| Avvisi recenti | Proiezione vocale mancante. | Codice approvato e ora dell’avviso. Un elenco vuoto verificato permette di dire «nessun avviso registrato». Una fonte assente produce «la fonte degli avvisi non è disponibile». |
| Spiegazione stato | Definizioni documentate e risposta fissa. | Per esempio «dato non aggiornato» indica che è trascorso il limite di freschezza della fonte. |
| Meteo | Proiezione F9 del planner BKL-031 verificata come formato. Reader disabilitato. | Precipitazioni, vento, raffiche, nuvolosità, umidità, punto di rugiada, intervallo locale, fonte e ora del run. Soglia 18 ore. Il testo dichiara dati scaduti, assenti o copertura parziale secondo il caso. |
| Aiuto, annulla, esci e richieste di comando | Modello italiano e risposte fisse. | Aiuto presenta la consultazione. Le richieste di comando instradate alla skill ricevono un rifiuto. |

AP-005 separa l’identità della skill dall’identità di chi parla. L’accesso pilota si basa sull’account proprietario. BKL-042 F7 è un precedente delimitato di consultazione. ADR-013 riserva le decisioni di readiness e sicurezza ai componenti responsabili. La skill ha il solo ruolo di consultazione.

## Operatività e collaudo

La Lambda usa un timeout di tre secondi e CloudWatch conserva i log runtime per sette giorni. Il codice evita di registrare il contenuto delle richieste. Il budget mensile è una soglia di notifica. Il runbook di disattivazione prevede blocco dei test Development, revoca controllata del permesso Lambda e verifica della mancata invocazione.

Il simulatore ha confermato l’apertura e alcuni percorsi deterministici, comprese risposte di fonte indisponibile. Il collaudo su Echo, la consegna della notifica budget e la prova di revoca restano da verificare. Il dettaglio del canale F9 e della prova sull’artefatto è nella [procedura di verifica](F9-ARTIFACT-VERIFICATION.md).

La review della PR #655 ha verificato che l’artefatto F9 serve al collaudo. L’adapter del candidato punta alla proiezione GitHub Pages. Inoltre, il bundle del deployment iniziale precede l’aggiunta del gestore ExplainUnavailableStatus. Il deployment Development successivo e la prova Skill I/O sono documentati sotto.

### Bundle candidato Development

Il bundle preparato dal commit 116332aee1cfe04703aa47bd3ab97c13aa71d9d2 contiene i quattro moduli runtime e package.json. La verifica di integrità ZIP è riuscita. SHA-256 del bundle locale C29C8B32D5ECD67C6B04966402D62188D384F2F27E1AF6C304DF58FB5EDC6772. Il reader F9 resta disabilitato durante la verifica dell'artefatto.

Il 28 novembre 2026 la console Lambda ha mostrato il codice aggiornato con SHA-256 corrispondente al bundle Development. Nel simulatore italiano Development, dopo l’apertura della skill, la frase «cosa significa lo stato non disponibile dell’osservatorio» ha prodotto in Skill I/O la risposta PlainText prevista. Skill I/O ha confermato nel JSON Input il tipo IntentRequest e il campo request.intent.name uguale a ExplainUnavailableStatus. Il reader F9 è disabilitato.

## Visita vocale al portale

Il saluto propone cupola, telescopi e fotografia. Le schede italiane descrivono il progetto documentato. Le risposte sono statiche e lasciano aperta la conversazione. La domanda sulle misure locali è distinta dalle previsioni F9.

| Intent | Esempio | Fonte pubblica |
|---|---|---|
| VisitDome | fammi visitare la cupola | [Portale DSG](https://maininimassimo-bit.github.io/digital-stargate-manual/chapters/03-struttura-cupola/) |
| ExplainTelescopes | quali telescopi ci sono | [Portale DSG](https://maininimassimo-bit.github.io/digital-stargate-manual/chapters/01-introduzione/) |
| ExplainImaging | come fotografate una galassia | [Portale DSG](https://maininimassimo-bit.github.io/digital-stargate-manual/chapters/17-acquisizione-automatica/) |
| ExplainTracking | come si insegue una stella | [Portale DSG](https://maininimassimo-bit.github.io/digital-stargate-manual/chapters/12-phd2/) |
| ExplainComputer | chi coordina gli strumenti | [Portale DSG](https://maininimassimo-bit.github.io/digital-stargate-manual/chapters/06-eagle/) |
| ExplainAllsky | come vedete tutto il cielo | [Portale DSG](https://maininimassimo-bit.github.io/digital-stargate-manual/chapters/27-sistema-allsky/) |
| ExplainWeatherStation | come misurate il meteo | [Portale DSG](https://maininimassimo-bit.github.io/digital-stargate-manual/chapters/26-monitoraggio-meteo-sicurezza-ambientale/) |
| ExplainArchive | che fine fanno le immagini | [Portale DSG](https://maininimassimo-bit.github.io/digital-stargate-manual/chapters/28-gestione-dati-archiviazione/) |

Alla domanda sui telescopi segue una scelta vocale fra il Celestron e il Quattro. Gli intent ExplainCelestron ed ExplainQuattro accettano anche «il primo telescopio» e «il secondo telescopio» nello stesso ordine della presentazione. Le caratteristiche nominali provengono dai capitoli [8](https://maininimassimo-bit.github.io/digital-stargate-manual/chapters/08-c8-xlt/) e [9](https://maininimassimo-bit.github.io/digital-stargate-manual/chapters/09-quattro-200p/).
La review del modello italiano ha aggiunto il campione «che tempo farà {Period}», le frasi complete per archivio e inseguimento e i riferimenti vocali a PHD2 e ZWO ASI290MC. Nel simulatore verificare separatamente «come funziona la cupola» e «apri la cupola» per confermare spiegazione e rifiuto del comando.
