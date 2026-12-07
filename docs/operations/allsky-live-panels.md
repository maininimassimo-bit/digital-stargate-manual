# Allsky: pannelli informativi esterni alla ripresa

Baseline dei pannelli verificata il **09/10/2026**, estensione vento verificata il **31/10/2026**, compatibilità con Allsky **v2026.10.01_01 verificata il 12/11/2026**, in Europe/Rome. Riferimento: [Capitolo 27 — Sistema Allsky](../chapters/27-sistema-allsky.md#2726-pannelli-informativi-esterni-alla-ripresa).

## Disposizione e contenuto

| Posizione | Contenuto |
|---|---|
| Alto sinistra, fuori dalla foto | **La notte a Manciano**: fase del cielo, altezza Sole/Luna, prossima alba in ora locale |
| Basso sinistra, fuori dalla foto | **Acquisizione**: timestamp dello scatto, esposizione, guadagno, temperatura del sensore, percentuale illuminata della Luna |
| Alto destra, fuori dalla foto | **Meteo locale · CloudWatcher**: temperatura ambiente, umidità, punto di rugiada, vento in km/h e ora della misura |
| Destra, sotto il meteo | **Cielo ed eventi**: stelle rilevate, fotogrammi/tracce candidate della notte, prossimo passaggio ISS previsto e Aircraft nell’area di Manciano |
| Fascia inferiore, fuori dalla foto | **Raspberry Pi**: temperatura CPU, RAM usata, disco libero e uptime |
| Dentro il fotogramma, basso sinistra | Soltanto logo Digital Stargate e scritta ridotti |

La mappa delle costellazioni resta sovrapposta alla fotografia, limitata al suo rettangolo. La geometria viene ricavata dalle dimensioni visualizzate e dalla calibrazione stellare precedente; i pannelli non introducono una nuova calibrazione ottica. I comandi delle gallerie e della mappa sono disposti in una barra orizzontale sopra il riquadro.

Il JPEG pubblico, gli archivi e le anteprime Home/Status ricevono il solo logo/scritta; i pannelli sono componenti della pagina Allsky e non vengono impressi nelle nuove immagini. Le fotografie storiche conservano le sovraimpressioni presenti al momento della loro acquisizione.

## Sorgenti e significato dei valori

| Dato | Sorgente e limite |
|---|---|
| Acquisizione | `tmp/extra/allsky_camera.json`; timestamp ricavato dal nome del fotogramma e esposizione `AS_EXPOSURE_S`. Gli aggiornamenti del pannello e del JPEG hanno cicli distinti: controllare l’ora dello scatto visualizzata. |
| Luna, Sole e ISS | Modulo `allsky_solarsystem` nella pipeline periodica. Sole, Luna e ISS abilitati; passaggi ISS visibili previsti su cinque giorni. È una previsione orbitale, non un rilevamento fotografico. |
| Prossima alba | Astral nell’ambiente virtuale Allsky, posizione configurata sul Raspberry ed elevazione 100 m; selezione dell’alba futura e conversione Europe/Rome, anche dopo mezzanotte e nelle ore diurne. |
| Meteo locale | CloudWatcher locale tramite CSV su EAGLE e proiezione Observatory Status già esistente. Allsky legge dal relay i soli campi richiesti; non collega direttamente la porta seriale o modifica il dispositivo. |
| Raspberry | Modulo `allsky_pistatus`; dati periodici ogni 60 secondi. Spazio libero espresso in GB decimali. |
| Stelle | Modulo nativo `allsky_starcount`, notturno, metodo Fast, scala 0,5, dimensione minima 6. Conteggio riferito alla porzione di cielo inclusa nella maschera, non a tutto il cielo. |
| Candidati meteore | File `meteors-*.json` nell’archivio locale della notte corrente. Mostra separatamente fotogrammi e tracce; più tracce possono appartenere a un fotogramma. Nessuna conferma automatica. |
| Aircraft | API pubblica [adsb.fi](https://adsb.fi/), area centrata sulla posizione approssimata di Manciano, raggio 27 NM (circa 50 km). Conta mezzi in volo con posizione recente ed espone un identificativo di volo disponibile. Non prova che l’aereo sia visibile nella foto; copertura ADS-B/MLAT incompleta. |

Il CloudWatcher locale resta distinto dalla sorgente SOLO già documentata per SQM. Questa integrazione non pubblica SQM, pressione o quantità di pioggia non validate nel flusso corrente. La velocità del vento è inclusa dal 31/10/2026 con unità km/h confermata dall’Owner; non viene dedotta una raffica. La temperatura ambiente è distinta da quelle del sensore fotografico e della CPU.

Le soglie descrittive dell’altezza del Sole sono: giorno ≥0°, crepuscolo civile da −6° a 0°, nautico da −12° a −6°, astronomico da −18° a −12°, notte astronomica sotto −18°. Non modificano la soglia di acquisizione Allsky né costituiscono un criterio di apertura della cupola.

Dal 12/11/2026 le maschere di analisi seguono la geometria della camera spostata: regione circolare prudente meno gli apparati, maschera meteore con bordo interno sfumato di 16 pixel e `config/overlay/images/star-digital-stargate-mask.png` binaria con margine interno di 20 pixel. Il precedente metodo con erosione ellittica di 51 pixel descriveva la maschera del 9 ottobre, ora storica. Il PNG stelle include il 51,68% dei pixel del fotogramma, non una misura della quota di cielo osservata; l’algoritmo applica ulteriori filtri. [Metodo, test e limiti](../chapters/27-sistema-allsky.md#2736-maschere-aggiornate-e-flag-camera-coerenti-con-snapshot-12-novembre-2026). Le immagini restano inalterate e senza cerchi sulle stelle. Luna, riflessi, nuvole ed esposizione influenzano il conteggio; non usarlo come misura calibrata di trasparenza o copertura nuvolosa. Il confronto fra notti richiede condizioni e parametri confrontabili.

L’accesso Aircraft usa la versione v3 documentata, senza credenziali o nuove sottoscrizioni. È una sorgente per uso personale non commerciale; il pannello include il collegamento e l’attribuzione richiesti. [Condizioni e limiti del servizio](https://github.com/adsbfi/opendata/blob/main/README.md). Airplanes.live ha restituito 403 nel tentativo di verifica; non è la sorgente attiva. Sul Raspberry non sono risultati attivi `dump1090` o `readsb`; nessun nuovo ricevitore è stato installato.

## Componenti, frequenza e scadenza

Percorsi relativi a `/home/pi/allsky`, salvo quelli assoluti:

| Componente | Funzione |
|---|---|
| `config/myFiles/live-panels/dsg-live-telemetry.py` | Lettura delle sorgenti e pubblicazione atomica dei soli dati selezionati |
| `html/allsky/dsg-live-data.json` | Proiezione pubblica consumata dal browser; senza credenziali, coordinate precise, seriali o configurazioni complete |
| `html/allsky/js/dsg-live-panels.js` | Aggiornamento del testo dei pannelli, tramite `textContent` |
| `html/allsky/css/dsg-live-panels.css` | Colonne esterne e fascia Raspberry; regole per impilare i pannelli sugli schermi piccoli |
| `html/allsky/index.php` | Struttura dei pannelli e inclusione dei file CSS/JS |
| `html/allsky/js/controller.js` | Mappa confinata al rettangolo della fotografia |
| `/etc/systemd/system/dsg-live-telemetry.service` | Servizio oneshot come utente `pi`, Python dell’ambiente virtuale Allsky; timeout 25 secondi |
| `/etc/systemd/system/dsg-live-telemetry.timer` | Aggiornamento ogni 30 secondi, avvio automatico dopo il boot |
| `/etc/lighttpd/conf-enabled/98-allsky-public-https.conf` | Eccezione pubblica per il solo `/allsky/dsg-live-data.json`; amministrazione e file riservati esclusi |

Il browser interroga la proiezione ogni 15 secondi. Il timer esegue le richieste esterne ogni 30 secondi, indipendentemente dal numero di visitatori; i timeout delle letture HTTP sono di 8 secondi. Il limite pubblico adsb.fi è una richiesta al secondo: la configurazione resta ampiamente al di sotto di tale limite.

Una proiezione complessiva vecchia di oltre 150 secondi produce “Non disponibile”. Camera, Raspberry e stelle sono accettati entro 180 secondi; stelle solo quando il fotogramma di riferimento corrisponde a quello della camera. Le effemeridi periodiche hanno una finestra di 600 secondi. Il meteo richiede qualità `CURRENT`, timestamp non futuro oltre la tolleranza di 30 secondi e scadenza `fresh_until_utc` ancora valida. Il browser ricontrolla tale scadenza. La lettura normalizza le frazioni di secondo prodotte da EAGLE per compatibilità con Python 3.9.

Aircraft richiede una risposta API recente entro 120 secondi e posizioni aggiornate entro 60 secondi. Errori delle sorgenti esterne mostrano indisponibilità, senza riutilizzare misure vecchie come se fossero attuali. Un guasto al collector non interrompe l’acquisizione Allsky.

## Verifica e manutenzione

Controlli effettuati il 09/10/2026: sintassi PHP valida; modulo Sole/Luna/ISS eseguito con esito `OK`; conteggi stelle reali nel log Allsky; dati CloudWatcher recenti; risposta adsb.fi dal Raspberry; servizio e timer operativi; valori presenti nei pannelli pubblici e logo ridotto nella foto. In quel momento il modulo ISS non prevedeva passaggi visibili nei cinque giorni successivi: è un risultato temporaneo, non uno stato fisso.

La verifica visiva è stata svolta nel browser interno desktop, con controllo della separazione dei pannelli dalla ripresa. La prova del viewport mobile non ha modificato le dimensioni effettive della superficie: il collaudo su un telefono reale resta aperto. Non sono stati attesi il cambio di giorno/notte, la prossima alba o un passaggio ISS, né è stata validata l’accuratezza dei conteggi rispetto a una classificazione manuale.

```sh
systemctl is-active dsg-live-telemetry.timer
systemctl status dsg-live-telemetry.service
journalctl -u dsg-live-telemetry.service -n 20 --no-pager
/home/pi/allsky/venv/bin/python /home/pi/allsky/config/myFiles/live-panels/dsg-live-telemetry.py
php -l /home/pi/allsky/html/allsky/index.php
```

Un servizio oneshot può essere `inactive` dopo l’esecuzione riuscita: verificare il risultato dell’ultima esecuzione e che il timer sia attivo. Se il meteo è indisponibile, controllare freschezza della proiezione CloudWatcher/EAGLE prima di attribuire il problema al sensore. Se tutte le voci sono indisponibili, controllare collector, età del JSON e accessibilità HTTP. Dopo modifiche al controller o al CSS/JS, aggiornare il riferimento di versione nella pagina e ricaricare il browser.

La WebUI amministrativa e `myFiles/footer.php` sono stati verificati con risposta pubblica 403 dopo l’aggiunta dell’eccezione JSON. Conservare tale separazione nelle successive modifiche.

## Backup e ripristino

Backup sul Raspberry, fuori dalla directory pubblica:

- `/home/pi/allsky-private-archive/live-panels-20261009-220648`: configurazioni notturna/periodica, overlay, pagina, controller e configurazione HTTPS precedenti ai pannelli;
- `/home/pi/allsky-private-archive/night-panel-20261009-221623`: pagina, CSS/JS, collector e configurazione periodica prima di “La notte a Manciano”.

Per annullare solo il riquadro astronomico ripristinare il secondo gruppo, incluso il precedente collector, e ripristinare l’interprete del servizio solo se necessario. Per annullare tutti i pannelli: disabilitare il timer, ripristinare il primo gruppo e la precedente eccezione HTTPS; validare PHP/lighttpd prima del reload. Conservare i file nuovi finché il ripristino non è verificato. Non cancellare archivi di immagini o candidati.

I sorgenti installati dei pannelli sono conservati anche in `config/myFiles/live-panels`; questa guida ne descrive la baseline ma non sostituisce un backup completo del Raspberry. Le configurazioni e i dati di accesso riservati non devono essere copiati nel repository pubblico.

L’integrazione è informativa e in sola lettura: nessun comando a EAGLE, CloudWatcher, cupola, montatura o router e nessuna modifica alla Safety Authority. Non sono stati aggiunti asset hardware o cambiati i contratti Observatory Status esistenti.


## Vento CloudWatcher in km/h — 31 ottobre 2026

Il pannello meteo include **Vento** fra punto di rugiada e ora della misura. La Home e `js/dsg-live-panels.js?v=20261031-wind` mostrano il valore con suffisso km/h, oppure **Non disponibile** se assente, invalido o scaduto. Un valore misurato pari a zero è valido; assenza e vento calmo non sono equivalenti.

### Sorgente e diagnosi

L’intestazione del CSV locale su EAGLE contiene `Wind Condition` e `Wind Value`. Le righe complete fornite dall’Owner riportavano `Windy` e valori fra 13,9 e 18,4. Una lettura iniziale con `Tail 1` era caduta sulla riga ancora in scrittura, troncata: i campi vuoti ottenuti non dimostravano assenza del sensore. L’esportatore esistente seleziona già l’ultima riga strutturalmente completa e parseabile.

`Export-CloudWatcherObservatoryStatus.ps1` lascia `systems.weather.wind_speed_kmh=null`, ma pubblica lo stesso valore in `diagnostics.wind_value_raw`. Il relay attuale conserva tale diagnostica. L’Owner ha confermato **km/h nell’app CloudWatcher**, quindi in questa installazione non serve una conversione. La sola presenza del numero non avrebbe consentito di dedurre l’unità.

### Mapping applicato su Allsky

Il collector `config/myFiles/live-panels/dsg-live-telemetry.py` include `wind_speed_kmh` nella propria allowlist. Usa prima il campo canonico; soltanto se assente prende `diagnostics.wind_value_raw`, e solo quando `systems.weather.source` è `CloudWatcher CSV` e `source_component` è `DSG.CloudWatcherCsvAdapter`. Non pubblica l’intero blocco diagnostico.

Restano obbligatori meteo `CURRENT`, istante osservato non oltre 30 secondi nel futuro e `fresh_until_utc` successivo all’ora corrente. Il valore deve essere un numero finito non negativo, distinto da un booleano; valori mancanti, stringhe o misure invalide rimangono `null`. Il browser verifica inoltre freschezza del meteo e della proiezione. Non vengono calcolate raffiche, medie o soglie di sicurezza dalla misura istantanea.

Questa compatibilità vale per l’unità locale confermata: se cambia l’unità CloudWatcher, verificare il mapping prima di continuare a interpretare la diagnostica come km/h. Il relay non fornisce un’attestazione automatica dell’unità del campo grezzo. L’esportatore e i processi EAGLE non sono stati modificati, evitando cambi locali al clone Git e interferenze con l’importazione scientifica. Nessun comando agli apparati, soglia meteo o Safety Authority è introdotto.

### Verifiche e ripristino

Verificati sintassi Python/JavaScript/PHP della Home, presenza della voce HTML e comportamento numerico per dato assente, zero, decimali e valori negativi. Il collector locale e il JSON HTTPS pubblico hanno mostrato misure aggiornate, fra cui **18 e 16,6 km/h** negli istanti controllati; non sono valori fissi attesi. La camera è rimasta attiva. Non è stato effettuato un confronto metrologico con un anemometro indipendente o un collaudo di tutti i browser.

Backup mirati precedenti: `weather-wind-20261031-183945` per Home/JavaScript/collector e `wind-source-20261031-184840` per il collector prima del fallback. Directory nella sola area privata del Raspberry. Per annullare l’intera funzione confrontare e ripristinare i soli tre file, aggiornando il riferimento cache; non sovrascrivere `configuration.json` o la calibrazione. Per annullare il solo fallback ripristinare il collector precedente: con il produttore attuale il pannello tornerebbe a mostrare “Non disponibile”. Il successivo [snapshot delle 18:50](allsky-configuration-backup.md) conserva la funzione completa; quello delle 18:21 conserva la ricalibrazione ma precede l’aggiunta del vento.


## Verifica dopo aggiornamento Allsky — 12 novembre 2026

Dopo l’installazione della v2026.10.01_01, collector, JavaScript/CSS dei pannelli, moduli periodici e relativa configurazione risultavano conservati. Nel browser sono stati verificati il meteo corrente con vento in km/h, dati di scatto e Raspberry, insieme al JPEG e alla mappa con timestamp coincidenti. La lettura meteo può apparire temporaneamente indisponibile quando la sorgente è scaduta: i controlli di freschezza non sono stati rimossi. La prova non equivale a validazione metrologica o a rilevamento fotografico di ISS/aircraft.

La Home usa per il controller integrato `js/controller.js?v=dsg-upgrade-20261112-v2`; il riferimento del JavaScript dei pannelli resta `js/dsg-live-panels.js?v=20261031-wind`. Geometria e sorgenti restano quelle documentate. [Intervento e limiti del controllo](../chapters/27-sistema-allsky.md#2735-aggiornamento-allsky-v20261001_01-12-novembre-2026); [backup corrente del 12 novembre](allsky-configuration-backup.md).


Dal controllo serale del 12 novembre le maschere aggiornate e Auto-Gain/Auto White Balance disabilitati sono descritti nel §27.36. Il passaggio non modifica i pannelli o la calibrazione della mappa. Il cambio di area analizzata richiede cautela nei confronti fra conteggi stellari storici e nuovi.


## Backend GPIO esplicito per la telemetria — 7 dicembre 2026

Il servizio periodico produceva ripetutamente `PinFactoryFallback: Falling back from lgpio: No module named 'lgpio'`. Il fallback su `RPiGPIOFactory` riusciva e la temperatura CPU era disponibile: l’avviso non attestava un’interruzione dell’acquisizione.

La correzione seleziona esplicitamente **`rpigpio`**, già installato e compatibile con il Raspberry Pi 4 locale, tramite il solo ambiente di `allskyperiodic.service`:

```ini
[Service]
Environment=GPIOZERO_PIN_FACTORY=rpigpio
```

Il file è `30-dsg-gpio-backend.conf` nella directory drop-in della unit. Non cambia l’ambiente di `allsky.service` e non modifica `allsky_pistatus.py`, il helper condiviso o la logica di lettura. Non sono state installate librerie né soppressi warning. Il test preliminare come utente del servizio, con `-W error`, ha letto la temperatura CPU senza avvisi e confermato `RPiGPIOFactory`.

Dopo backup e validazione systemd, ricaricata la configurazione e riavviato soltanto il servizio periodico. Verificati aggiornamento successivo del JSON Pi Status, assenza di nuovi fallback nella finestra osservata, acquisizione attiva e file protetti invariati. Le righe di warning storiche rimangono consultabili; la terminazione al momento del riavvio era intenzionale. La verifica non garantisce assenza di ogni anomalia futura e non affronta i reset USB della camera.

La scelta è specifica di questo impianto Pi 4/Bullseye. Non copiarla automaticamente su Pi 5 o su un ambiente senza RPi.GPIO. Una futura migrazione deve rivalidare backend e dipendenze. [Riferimento GPIO Zero](https://gpiozero.readthedocs.io/en/stable/api_pins.html); [procedura di rollback](allsky-configuration-backup.md#backup-mirato-del-backend-gpio-7-dicembre-2026).
