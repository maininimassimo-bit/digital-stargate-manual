# Checklist per la visita a Manciano

**Rete dell’osservatorio · Riferimento [B2-B1](B2B1.md) · 18 dicembre 2026**

Data __________ Operatore __________ Referente remoto __________ Finestra __________

Le verifiche iniziali possono essere svolte senza scollegare apparati. Le prove con modifiche o interruzioni vanno autorizzate separatamente. Annotare i risultati su una copia privata.

## 1 · Preparazione e sicurezza

- [ ] Portare PC con Ethernet e adattatore, cavi di scorta, smartphone su rete indipendente, etichette, inventario privato e certificato pubblico verificato.
- [ ] Verificare disponibilità di backup cifrato recente, strumento di recupero e chiave separata. Provare la lettura prima della partenza.
- [ ] Confermare con il responsabile la finestra, l’assenza di acquisizioni e la disponibilità dei comandi locali della cupola. Verificare gli interblocchi secondo la procedura del sito.
- [ ] Fotografare privatamente ed etichettare alimentazione, UPS, WAN Starlink, LAN, GPS e connettori cellulari. Non scambiare le prese.
- [ ] Verificare accesso cablato e contatto telefonico esterno. Senza gestione locale funzionante sospendere i test invasivi.

## 2 · Diagnostica prioritaria senza disconnessioni

- [ ] **B08–B10.** Annotare SIM attiva, ora, contatori SMS e registro switch prima della prova. Distinguere l’ora del messaggio dall’ora dell’evento. Verificare se arrivano ancora email duplicate e confrontare con le automazioni RMS.
- [ ] **GPS.** Controllare visivamente integrità del cavo esterno, adattatori, percorso e connettore GPS. Annotare satelliti, fix e avvisi per 15 min a cielo libero. Se restano a zero, pianificare prova con antenna compatibile nota e assistenza tecnica. Non intervenire in quota senza personale attrezzato.
- [ ] **VPN.** Identificare il proprietario del profilo ausiliario in errore e verificarne la necessità. Non intervenire sui tunnel operativi. Conservare solo estratti privi di credenziali.
- [ ] **B11.** Confrontare impronta del certificato LAN con il riferimento custodito, provare login HTTPS, RMS alternativo e client HTTP periodici. Rinviare redirect se un client dipende da HTTP o manca il recupero.
- [ ] **B13.** Associare ai tre client apparato, alimentazione, ruolo, SSID e dipendenze. Identificare prima il dispositivo generico. Non togliere alimentazione alla presa per identificarla.

## 3 · Solo per le prove autorizzate

- [ ] **B14.** Censire anche dispositivi spenti. Provare WPA2-AES su un AP alla volta con PC cablato. Ripristinare la cifratura precedente se manca un apparato necessario.
- [ ] **B15.** Da smartphone Guest verificare DHCP, DNS e Internet, poi blocco verso LAN, router e altri ospiti. Se un servizio operativo dipende dalla rete Guest ripristinare la configurazione precedente.
- [ ] **B16.** Prima misurare lo stato normale. Solo con LTE pronta e operatore presente scollegare il solo collegamento WAN dati individuato. Cronometrare uscita mobile, RMS, OpenVPN e nuovo JPEG. Ricollegare subito in caso di regressione.
- [ ] **B17.** Provare separatamente Iliad e ho. prima con Starlink disponibile. Solo in sessione dedicata verificare la doppia commutazione automatica e il rientro dopo almeno 30 minuti. Verificare SMS e ripresa del traffico, senza ripetizioni inutili.
- [ ] **B18–B19.** Riprodurre guasti multipli e recupero watchdog su banco isolato. Usare solo hardware di riserva compatibile per il ripristino. Evitare identità RMS o VPN duplicate.
- [ ] **B20.** Registrare per ogni SIM e posizione banda, ECI, RSRP, RSRQ, SINR, perdita, RTT e upload. Ripetere a parità di orario e durata. Nessun acquisto o fissaggio definitivo sulla sola base del segnale istantaneo.

## 4 · Verifica dopo ogni singolo intervento

| Ora e azione | WAN prevista e ping | RMS aggiornato | Due tunnel e traffico | Allsky TLS, pagina e JPEG nuovo | Automazione locale | Esito |
|---|---|---|---|---|---|---|
| Iniziale | | | | | | |
| 1 | | | | | | |
| 2 | | | | | | |
| 3 | | | | | | |
| Finale | | | | | | |

**Fermarsi** in caso di perdita del controllo locale, interblocchi incerti, mancato recupero della gestione alternativa, isolamento errato o servizio critico indisponibile. Ripristinare il cablaggio Starlink e l’ultima modifica nota. Verificare i servizi prima di riprendere.

- [ ] Confermare Starlink primaria, SIM1 pronta, assenza di switch ciclici, tunnel e nuovo fotogramma dall’esterno. Dopo il rientro osservare almeno 30 minuti.
- [ ] Controllare dispositivi critici, chiusura sessioni di manutenzione e backup finale. Registrare anomalie aperte, responsabile e data di riesame.

Esito __________ Note ____________________________________ Firma __________
