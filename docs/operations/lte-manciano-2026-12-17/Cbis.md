# Manciano · B2-B1 bis, C01–C04

**18 dicembre 2026 · Europe/Rome** · [Rilievo iniziale](B2B1.md) · [Checklist aggiornata](Visita-Manciano.md)

## C01 · Avvisi e commutazioni

Il registro persistente mostra una seconda coppia automatica il 18 dicembre. Alle 09:12:45 la connessione dati mobile fallisce e subentra ho. Alle 10:15:15 il router rientra su Iliad per timeout. Durata 62 min 30 s, compatibile con il secondo intervallo progressivo di 60 minuti. La prima permanenza era di 31 min 19 s. Non è documentata una caduta di Starlink. Il registro SMS mostra invii alle 09:13:03 e alle 10:17:07. Contatori locali Iliad 4/10 e ho. 3/10.

Alle 11:04 il registro volatile conteneva 41 righe di switch in circa 21 minuti. I timestamp dei messaggi non coincidono con quelli dei cambi reali. La vista cloud delle automazioni RMS non mostrava regole. Il router ritentava l’invio dello stesso testo di rientro anche con identificativi di direzione diversi.

**Intervento delle 11:07.** Sul backup iniziale, delle 221 sezioni due erano SMS, quattro RMS complete e 215 parziali. Due delle complete erano copie con ordine dei campi diverso. Tutte le sezioni parziali contenevano solo coppie campo-valore già presenti in una singola regola completa. Sono state conservate le due sezioni SMS originali e una regola RMS completa per direzione. Verifica preliminare locale e sul router con la stessa impronta attesa, controllo di assenza di modifiche pendenti, sostituzione atomica e rilettura di quattro regole. Nessuna azione email aggiunta.

La coda già avviata continuava a riproporre i messaggi precedenti. Per separarla dalla configurazione corretta si è atteso il blocco nativo con verifica di tipo, direzione, data e ultimo evento. Nessun nuovo switch provocato. **La prova del recapito resta da effettuare al prossimo cambio**, senza confondere numero di righe di log, SMS e messaggi effettivamente ricevuti.

Alle 11:16:38, dopo oltre cinque minuti senza avanzamento su socket locale, è stata salvata una copia della coda ed è stato terminato con SIGTERM il solo processo di ritentativo identificato per PID, padre e comando. Lo script del produttore ha liberato il blocco e i processi in attesa sono ripartiti. Alle 11:21:11, ottenuta l’esclusiva, sono stati isolati tre record riferiti al vecchio rientro. Il blocco è stato rilasciato. Copie di quarantena temporanee sul dispositivo, non destinate alla reiniezione e non persistenti al riavvio. Il firmware ha rimosso la sola voce cron di ritentativo e riavviato cron alle 11:21:13. Il programma Messaged contiene esplicitamente le operazioni di creazione e rimozione di questa voce. Nessuna modifica manuale a cron. I contatori SMS sono rimasti 4 e 3. Alle 11:23:08 coda assente, cron e registro eventi attivi, nessun altro messaggio dopo le 11:20:41. La finestra è breve e non comprende un nuovo switch.

## C02 · Diagnosi OpenVPN

Il profilo ausiliario di autenticazione Teltonika è abilitato, punta a un servizio RMS e richiede un file di autenticazione locale assente o vuoto. Il log riporta file assente. Lo script di avvio distingue l’istanza RMS e prevede un nuovo tentativo dopo 120 s per impostazione predefinita. Uscite fatali alle 11:08:16 e 11:10:16, coerenti con il timer. La gestione RMS tramite MQTT e due processi OpenVPN separati hanno continuato a funzionare.

La funzione non può essere dichiarata obsoleta dal solo errore. Nessuna sostituzione di credenziali, disattivazione o riavvio VPN. Prima di correggere il provisioning, verificare con Teltonika se l’istanza debba essere abilitata stabilmente sul firmware legacy, quale funzione generi il file e se sia possibile ripristinare solo tale istanza. Annotare separatamente il test di accesso amministrativo e i tunnel dati.

## C03 · Diagnosi GPS e GNSS

Il modem EC25 riporta GNSS attivo, sorgente NMEA abilitata e uscita USB NMEA. Le interrogazioni dirette restituiscono errore di posizione 516, GGA con qualità zero, RMC V e GSA modalità 1 senza satelliti usati. GSV dichiara prima nove e poi otto satelliti in vista, con campi angolari mancanti. La lettura di zero satelliti e zero fix di gpsctl non basta a concludere che nessun segnale raggiunga il ricevitore. Anche il modem non ottiene una posizione valida, quindi l’anomalia non è circoscritta alla visualizzazione RMS.

Nessun cambio di costellazione, reset del modem o intervento sull’antenna. Il riferimento del [produttore del modem](https://forums.quectel.com/t/ec25-gps-error-516/27410) associa 516 alla mancata acquisizione della posizione. Per la prova in sito seguire le indicazioni di [Teltonika sul posizionamento](https://wiki.teltonika-networks.com/view/RUT955_GPS) e confrontare due antenne nelle stesse condizioni. Se solo la seconda funziona, verificare separatamente cavo e antenna. Se nessuna funziona, occorre escludere disturbi, alimentazione dell’antenna e guasto del ricevitore.
## C04 · Celle 320008 e 320010

[Serie radio estesa](C04-radio.csv) · [Profili campionati](C04-profili.csv) · [Punti indicativi KML](C04-stime.kml)

421 campioni RMS dal 17/12 alle 00:03:20 al 18/12 alle 11:08:50 CET, intervallo massimo 307 s. Incorporano il periodo del primo verbale. 401 letture Iliad e 20 ho. Tutte indicano LTE connesso al campionamento. Le mediane sono calcolate per eNodeB sugli intervalli in cui è servente, senza confronti simultanei.

| eNodeB | Campioni | Settori osservati | RSRP dBm | RSRQ dB | SINR dB |
|---|---:|---|---:|---:|---:|
| 320008 | 147 | 39, 3, 21, 45 | −120 | −18 | −5,7 |
| 320010 | 47 | 2, 20 | −118 | −20 | −11,1 |
| 320080 | 139 | 6, 12 | −109 | −18 | −12,1 |
| 320310 | 12 | 1 | −111,5 | −17 | −6,1 |
| 67444 (ho.) | 20 | 33, 43 | −114 | −17 | −5,4 |

Il 320008 offre un SINR mediano migliore del 320010 di 5,4 dB con RSRP inferiore di 2 dB. Le letture dirette del modem alle 11:05 e 11:08 confermano 320008, PCI 376, prima settore 3 B3 (EARFCN 1650), poi settore 39 B1 (400). Il 320010 settore 2 era su B3 alle 08:20. Non estendere la banda a tutti i campioni. Entrambi gli ultimi campioni Iliad prima dei due switch automatici erano sul 320008. Alle 09:08:23 valori −126 dBm, −19 dB, −17,3 dB. Il campionamento a cinque minuti non identifica la causa del guasto.

### Geolocalizzazione e prova sul campo

Filtro LTE, Italia 222, rete 50 sullo [snapshot OpenCellID del 6 ottobre 2026](https://huggingface.co/datasets/yuiseki/opencellid/resolve/main/parquet/2026-10-06/cell_towers.parquet). Escluso un record di rete 01 con lo stesso eNodeB numerico. Coordinate di cella con un solo campione ciascuna e campo range 1.000 m, non un intervallo di confidenza. Dati derivati da [OpenCellID](https://opencellid.org/) con licenza [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). Distanze e azimut WGS84 dalla cupola. Riferimenti magnetici con declinazione +3,978° dello [studio LTE](index.md).

| eNodeB / ECI di riferimento | Aggiornamento UTC | Lat, lon stimate | km | Nord vero | Magnetico | LOS min m | 60% F1 min B3 / B1 m |
|---|---|---|---:|---:|---:|---:|---:|
| 320008 / 81922069 | 16/09/2025 | 42,3546 · 11,5977 | 14,23 | 168,53° | 164,55° | −1,22 | −7,58 / −7,11 |
| 320010 / 81922560 | 16/09/2025 | 42,2975 · 11,6731 | 22,21 | 155,95° | 151,97° | +4,00 | +4,00 / +4,00 |
| 320010 / 81922561 | 11/02/2026 | 42,3046 · 11,6512 | 20,80 | 159,62° | 155,64° | +4,00 | +4,00 / +4,00 |

Il settore 21 del 320008 è presente in 12 campioni RMS. I settori 0 e 1 del 320010 sono solo riferimenti dello stesso eNodeB. Non è confermata la posizione dei pali. Profili [SRTM 30 m via OpenTopoData](https://www.opentopodata.org/datasets/srtm/) con 81 punti per tratta, antenne ipotizzate a +4 e +25 m, raggio terrestre efficace 4/3. Margine calcolato sottraendo al segmento tra le antenne terreno, curvatura e, per F1, il 60% del raggio della prima zona di Fresnel. Campionamento ogni 178–278 m circa, ostacoli locali e vegetazione non modellati. Un minimo positivo non garantisce visibilità reale.

**Prova consigliata.** Ampliare la scansione a 153–170° veri. Includere 156°, 160°, 164° e 169°, poi affinare di 2° sul miglior intervallo. Confrontare con la posizione iniziale, attendere almeno 3 minuti per direzione, registrare ECI e banda a ogni variazione e ripetere in due fasce orarie su entrambe le SIM. Premiare SINR stabile, perdita bassa e upload ripetibile. Nessun puntamento definitivo o blocco di banda dalle sole stime.

## Controlli e ripristino

| Ora CET | Operazione | Verifiche |
|---|---|---|
| 11:04:37 | Stato iniziale | Starlink 2/2 su Ethernet, RMS connesso, due tunnel attivi. Pagina e JPEG Allsky HTTP 200 alle 11:02:57 e 11:06:24. |
| 11:07:11 | Consolidamento notifiche | Starlink 2/2, comando RMS riuscito, stessi processi OpenVPN con byte ricevuti in aumento. Pagina e JPEG HTTP 200 alle 11:07:22 e 11:07:54, con nuova immagine delle 11:07:23. |
| 11:16:38 | Rilascio del singolo tentativo di invio | Starlink 2/2, RMS e due tunnel invariati, pagina e JPEG HTTP 200 alle 11:16:50 con immagine delle 11:16:45. |
| 11:18 | Rilettura | Il ping delle 11:18:14 non ha restituito statistiche conclusive. Ripetizione alle 11:18:27 con 2/2. Traffico VPN e Allsky HTTP 200 alle 11:18:43. |

Alle 11:21:25, dopo la quarantena, Starlink 2/2, comando RMS riuscito, traffico sui due tunnel. Pagina e JPEG Allsky HTTP 200 alle 11:21:36, immagine delle 11:21:24.

Backup RMS delle 11:02:26 e 11:17:57 protetti anche in locale con AES-256-GCM. Verifiche di decifratura, SHA-256, gzip e tar su 193 file, 192 percorsi distinti. Solo il file di notifica e il database delle metriche differiscono. Confermata l’identità byte per byte delle quattro sezioni conservate. Le code temporanee non fanno parte del ripristino della configurazione.

In caso di regressione recuperare dal backup iniziale il solo file delle notifiche, verificare l’assenza di aggiornamenti intervenuti e ripristinarlo in manutenzione. La versione precedente contiene duplicati. Non reintrodurre automaticamente messaggi vecchi. Ricontrollare i quattro servizi, le due direzioni, gli SMS e i contatori. Nessun ripristino integrale in produzione.

La copia conclusiva delle 11:22:10 è stata verificata con la stessa procedura. Rispetto alle 11:17 cambia, oltre alle metriche, la sola riga cron di ritentativo. Alle 11:23:08 Starlink 2/2, gestione RMS e due tunnel operativi. I campioni non escludono brevi interruzioni tra le letture.
