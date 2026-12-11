# BKL‑046 · Qualifica del pilota MARS/MGC

Aggiornamento dell’11 dicembre 2026 per il pilota DECam r di Orione. L’inventario della milestone conserva 4.920 requisiti, 25 assi aperti, sette famiglie aperte e zero chiusure scientifiche. Le evidenze qui riportate riguardano il percorso di correzione MGC. [Contesto scientifico](README.md) · [Custodia e rapporto](CUSTODIA-E-RAPPORTO.md)

| Controllo | Evidenza verificata in replica | SHA‑256 del riscontro |
|---|---|---|
| Chiusura e rapporto nella stessa esecuzione | Il testimone Qt originale è stato chiuso normalmente. La misura ha coperto 8.376.324 pixel su prodotti XISF sintetici. Il rapporto firmato è stato riletto e verificato prima del rilascio degli handle. | `0fafa6c7a49c319bc8360a858067506edbf63484888d69e3d8f9914dd12218ba` |
| Controlli prima della firma | Il lettore ha verificato il FITS di Orione e il legame tra script, profilo, mandato di avvio e ricevuta di consumo. Ha respinto alterazioni del verbale, del modello e del riscontro della finestra. | `3b981ecfb159dd16c9f935c10db8cbf90fa60d39f2a78fa1a8e6c1f0707ce95a` |
| Canale grafico | Tre riscontri della stessa finestra Qt sono stati confermati sulla named pipe Win32. Una risposta riusata, un’identità difforme, un’iscrizione in scadenza e una prenotazione cambiata sono state respinte. | `65d7678146ca35f0bdc0ba0022fdf02a52ae7ab6ab6f9f63f17351cc0cde85f6` |
| Ordine delle revisioni | La firma RQ fa riferimento all’impronta dell’esatta ricevuta ARB. Il collaudo ha usato chiavi effimere e ha respinto una ricevuta ARB assente, invalida o diversa. | `7811f6d3ff484b1c53f3e48941c3b44d0183393f835118262fc1e991cca87812` |
| Pacchetto di qualifica SCM | La prova dai file estratti ha ottenuto tre riscontri grafici, due firme DPAPI e la ricevuta di rilascio del registro R4 di prova. Il processo di prova operava con il token interattivo. | `7965b716485a99769725f905a9ba48e79e0fe24081ab6ba3bfab2613e33b6c4f` |

La qualifica in sessione 0 attende il consenso Windows. Per la prova nativa servono inoltre l’attestazione specifica, le ricevute operative ARB e RQ e l’ammissione R4. La validazione scientifica richiede ancora che PixInsight produca le due immagini dalla stessa invocazione e che vengano verificati la formula di correzione e il significato fisico della scala numerica. [Coordinamento e attestazioni](https://github.com/maininimassimo-bit/digital-stargate-manual/pull/659)

## Separazione del fondo additivo e del guadagno spaziale

Le forme spaziali del banco provengono dai residui DECam di due esposizioni di Orione. Costruiamo anche il caso limite in cui fondo additivo e guadagno hanno esattamente la stessa forma. Ripetendo una sola illuminazione, il sistema ha rango 1 e ampiezze additive e moltiplicative diverse producono le stesse immagini. Due illuminazioni distinte rendono il sistema risolvibile nel modello con forme note.

In 400 repliche per condizione con rumore simulato di 30 ADU per campione e termini iniettati da 100 ADU, i livelli 0,99 e 1,01 producono un 95° percentile dell’errore assoluto di circa 261–291 ADU sui due coefficienti. Con livelli 0,75 e 1,25 l’intervallo scende a circa 10–10,5 ADU. Nel caso ideale di un buio e un flat, con livelli 0 e 1, resta fra circa 3,2 e 5,2 ADU.

Le forme, i livelli e il rumore sono noti al banco. Il risultato quantifica l’identificabilità numerica e l’amplificazione del rumore. La risposta del modello MGC nativo e la calibrazione del guadagno fisico richiedono ancora evidenza.

[Riscontro e impronte dell’archivio](MGC-identificabilita-additivo-guadagno-riscontro.json)

## Controllo dell’illuminazione sui flat DECam S12

Su due notti del programma 2013A-9999, otto coppie a 1, 4, 8 e 12 secondi sono racchiuse da flat di riferimento a 2 secondi. Il segnale misurato fra i riferimenti cambia tra circa −0,53% e +3,25%. Dopo la normalizzazione ai riferimenti, un modello con guadagno e offset stimato su una notte non supera il semplice rapporto fra tempi di posa nell’altra, per nessuno dei due amplificatori.

Sedici verifiche su flat da 2 secondi esclusi dalla propria interpolazione misurano un errore mediano assoluto di circa 0,10–0,11%, con un massimo del 2,77% sulla stessa esposizione per entrambi gli amplificatori. Le verifiche condividono alcuni riferimenti e hanno intervalli di interpolazione più lunghi di quelli delle coppie a durata variabile. I dati documentano la deriva relativa su un CCD in due notti. Restano aperte la calibrazione del guadagno fisico e la validazione MGC nativa.

[Misure e impronte degli archivi](DECam-S12-ancore-flat-riscontro.json)

## Trasferimento della PSF tra F658N e F660N su N11B

Per ognuna delle due direzioni tra F658N e F660N, abbiamo stimato un kernel simmetrico e normalizzato su due stelle di una visita e l’abbiamo applicato alla terza stella dell’altra visita. I 24 confronti incrociano le due visite, i due centraggi e le tre stelle lasciate fuori a turno.

Da F658N a F660N, il residuo migliora di almeno il 5% in 6 confronti su 12 e peggiora in 3. Da F660N a F658N, nessun confronto raggiunge il 5% di miglioramento e il residuo peggiora in 6. Il test misura la trasferibilità locale sui tre oggetti selezionati. Un kernel comune per la misura del contrasto Hα resta da qualificare.

[Riscontro e impronte dell’archivio](N11B-ACS-PSF-trasferimento-bande-riscontro.json)

### Convoluzione incrociata e segno del contrasto Hα su N11B

La convoluzione incrociata riduce il residuo tra i profili stellari di almeno il 5% in 12 prove su 12 rispetto alle immagini originali. Se entrambe le bande ricevono come controllo lo stesso kernel medio, il miglioramento rispetto a quel controllo resta in 2 prove su 12 e il residuo peggiora in 8. Le prove escludono una stella e una visita dalla stima dei kernel.

Applicando i due metodi alla misura Hα su supporto comune, il contrasto nell’apertura piena resta negativo entro 3″ e positivo entro 5″ in entrambe le visite. Entro 5″, la differenza visita 02 meno visita 01 è positiva senza convoluzione e diventa negativa nei sei scenari di convoluzione incrociata e nei sei scenari con kernel uguale. Solo F658N e F660N sono convolute. Lo studio misura la sensibilità del confronto tra visite e lascia aperta la qualifica del flusso fisico.

[Riscontri e impronte degli archivi](N11B-ACS-PSF-comune-Halpha-riscontro.json)

## Rumore di lettura e rumore fotonico su DECam S12

Nelle differenze fra coppie di esposizioni, il rapporto tra varianza misurata e varianza a pixel indipendenti in aperture quadrate di 16 pixel per lato è 2,34–6,30 nei dark da 300 s e 0,97–1,06 nei flat di cupola. Nei dark la varianza varia fortemente fra amplificatori e coppie. Il test non isola la sola elettronica di lettura.

Fra le 13 pose brevi di cielo, tre in banda g soddisfano su entrambi gli amplificatori il criterio nominale di regime misto. Nelle differenze spaziali, la varianza in queste tre pose è 0,99–1,05 volte la previsione nominale a distanze da 1 a 8 pixel. Le sette pose in u ricadono nel regime prevalentemente di lettura secondo i valori nominali degli header. Le pose brevi hanno puntamenti diversi, quindi il confronto lascia aperta una misura temporale appaiata dei due contributi. Il nuovo riscontro riporta la notte corretta ricavata dalla directory d’archivio.

[Riscontri e impronte degli archivi](DECam-S12-regimi-rumore-riscontro.json) · [Archivio NOIRLab](https://astroarchive.noirlab.edu/)
