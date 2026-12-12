# Orion Correction in replica su DSG‑Shared

Il pilota BKL‑046 deve misurare la correzione MGC sui dati DECam di Orion, verificare gli output sul processo PixInsight originale e rileggere il dossier scientifico prima del rilascio R4.

Il passaggio al codice R18 installato è stato collaudato con un registro isolato. Con il dossier di prova valido, il rilascio è avvenuto dopo l’uscita del testimone. I casi con dossier alterato, richiesta diversa e pacchetti multipli hanno conservato la prenotazione di prova. L’orchestrazione rifiuta spazio insufficiente e validità troppo breve prima di chiedere la prenotazione. Le sei directory NTFS della firma sono state collegate alla stessa prenotazione e all’identità del processo del coordinatore nella replica.

Il pacchetto SCM riallineato ha riprodotto nella sessione interattiva tre osservazioni della finestra Qt, tre osservazioni dell’uscita e lo scambio di firme effimere. Il collaudo R6 su DSG‑Shared ha verificato il token ristretto in Sessione 0, tre osservazioni della finestra testimone e tre riscontri della sua uscita. Il servizio temporaneo è stato rimosso. Il collaudo ha usato il registro di replica e le copie locali dei materiali R4, confrontate con gli SHA‑256 dell’installato. La lettura diretta di K: dal token di produzione resta da qualificare. [Riscontro SCM R6](Orion-Correction-SCM-R6-riscontro.json).

I cinque record pubblici della candidata precedente risultano iscritti per Orion Differential. Il pacchetto di iscrizione dedicato a Orion Correction ha verificato cinque prove di possesso con chiavi effimere, cinque riletture DPAPI e cinque rifiuti incrociati tra ruoli. Ha anche respinto record per un’altra operazione, un altro SID o un altro ruolo, una chiave duplicata e una firma alterata. La revisione tecnica ha rilevato che l’installatore deve gestire gli errori intermedi e il ripristino senza lasciare servizi temporaneamente attivi.

Restano l’iscrizione nel contesto operativo, la qualifica dei firmatari con il token effettivo, l’attestazione, le ricevute ARB e RQ, il preflight con spazio sufficiente e l’ammissione R4 per la prova scientifica. Le prove qui descritte hanno richiesto zero ammissioni canoniche, zero avvii di PixInsight e zero chiusure scientifiche.

| Evidenza | SHA‑256 dell’archivio o del riscontro |
|---|---|
| R16 e collegamento al coordinatore | `4c04937a7dcd6f5b7adea77c697e17feb2eb0469f4ecb129906c20f2dc87fc94` |
| Orchestrazione R17 in replica | `cebdd180afd859323963bd267cb0371245aaddcbc22d612e87bd9bbc7aec25ac` |
| Canali NTFS R17 in replica | `787c430e25c0ab7c63cf20e1fd11b36896f45a9cb4663bfa951b8966ce71d06c` |
| Pacchetto di qualifica SCM riallineato | `3715b3322baaac8ce6d3b39c876a6d62b19e94fb0e4f4df61761d4ce52656ce3` |
| Rilettura dell’ambito dei record pubblici | `ea6a6d7425478a831acae1cb701b0067b2ae7beea0f0d7b6a3e00369fb2e95e9` |
| Iscrizione Correction e prova effimera | `01e76b6463863a558b088f07b839fe5f1c038b881d5a4be55002a7492a41329d` |

## Consumo dei mandati dopo un arresto del processo

Le revisioni ARB e RQ hanno approvato il collaudo in replica. Nei sei casi funzionali, il launcher ha scritto la ricevuta prima dell'effetto simulato. Ha respinto mandati riferiti a un'altra richiesta e ha bloccato l'effetto quando il mandato è scaduto dopo la scrittura.

Due processi distinti sono stati arrestati subito dopo la scrittura della ricevuta di avvio o chiusura. In entrambi i casi i byte riletti coincidevano con la risposta del verificatore. Un nuovo processo ha tentato una seconda pubblicazione, che è stata respinta, e ha riletto la ricevuta intatta.

Il test usa lock NTFS e pubblicazione esclusiva su O:. L'attestazione, l'ammissione R4 e la grafica sono simulate. Restano da qualificare il recupero operativo, la tenuta in caso di perdita di alimentazione e gli import transitivi Python. [Riscontro della replica](Orion-Correction-Mandati-Arresto-Replica-riscontro.json)
    
## Qualifica del broker per il servizio SCM

La revisione R7 ha rilevato che il servizio e l'osservatore tentavano di aprire il token l'uno dell'altro.
R9 verifica sul canale locale l'identità del mittente e controlla la stessa proiezione R4 a due checkpoint.
L'osservatore ha verificato identità, SHA-256 e DACL del file di replica a ogni passaggio.
Il collaudo interattivo ha osservato tre volte la finestra e tre volte l'uscita e ha usato chiavi effimere.

Nella replica il file era leggibile. Il codice Win32 5, richiesto per il token ristretto, è stato riprodotto mediante simulazione del risultato Win32.
ARB ha approvato la candidata a condizione che la microprova d'identificazione riesca con il servizio reale in Sessione 0.
Dopo tale verifica resta la revisione RQ del collaudo diagnostico. La qualifica di produzione e l'ammissione R4 restano aperte.
[Riscontro SCM R9](Orion-Correction-SCM-R9-riscontro.json)

