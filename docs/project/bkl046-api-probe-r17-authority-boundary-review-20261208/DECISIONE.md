# R17-01 · Decisione proposta sulla custodia e sugli effetti

**Stato: proposta per riesame tecnico.** Questo dossier riunisce i collaudi della componente condivisa fra BKL-046 e il launcher API-probe BKL-051. Il soggetto consolidato precedente resta bloccato. La proposta non modifica il piano congelato e non costituisce l'approvazione indipendente del launcher.

## Requisito e confini osservati

Il fascicolo R17 richiede che il soggetto che esegue la chiamata nativa possa verificare la custodia originale, con prova della perdita dopo start e prima della chiamata. Il riesame successivo richiede di specificare anche la semantica del permesso già pubblicato. Per valutare il requisito occorrono evidenze distinte per creazione del processo, esecuzione del codice nativo, pubblicazione permanente e rilascio.

| Confine | Riscontro dimostrato in replica | Residuo |
| --- | --- | --- |
| Creazione | Prima della chiamata la perdita già osservabile può essere respinta. Il processo originale viene creato sospeso con appartenenza al Job Object verificata prima della ripresa. | La prova copre le barriere esplicite attorno alla chiamata. Non copre la terminazione dentro CreateProcessW, né il launcher PixInsight integrato. |
| Custode | Il padre chiude l'handle temporaneo del job prima della ripresa tramite la catena Node/Python FD4/FD5. Nel banco, il custode rimane l'unico titolare del job. | Restano da congelare insieme launcher, adattatore e custode e da qualificare la catena completa nella sessione interattiva autorizzata. |
| Perdita del padre | Il custode può osservare l'uscita e chiudere il job conservando la prenotazione. Con chiusura ritardata è stato riprodotto un effetto dopo l'uscita del padre. | Il job è una risposta alla perdita, non una revoca atomica di ogni effetto in corso. |
| Uscita e conservazione | Il codice zero compare anche dopo la terminazione di un testimone mediante il job. I nuovi controlli richiedono ripresa e assenza di revoca. Lo staging rende la coppia ZIP/rendiconto verificabile prima della rinomina. | Il completamento ordinario richiede le evidenze UI, il percorso dal padre originale e la conferma di rilascio. Una rinomina già conclusa può lasciare file completi senza conferma. |
| Nuova ammissione | I casi di perdita dell'autorità hanno conservato i record di acquisizione e il candidato R4 ha respinto le nuove richieste. | Questa protezione non attesta l'esito del primo processo o la scienza. |

## Regola proposta per i candidati API-probe senza immagini

Avvio ordinario ammesso soltanto con la prenotazione e gli handle originali. Il padre rifiuta una perdita già osservabile al punto di avvio e alla ripresa. Il custode conserva il job non ereditabile. La perdita del padre o del custode impone HOLD, senza nuova acquisizione, ripresa, pubblicazione ordinaria o rilascio automatici.

La proposta considera il risultato diagnostico non ancora pubblicato come evidenza dell'operazione isolata fino alla verifica di chiusura. Se un'istanza già ripresa produce un effetto durante l'intervallo di cancellazione, l'effetto può essere ammesso unicamente nel perimetro di lavoro isolato e con quell'operazione ancora trattenuta. Un file locale, anche completo, non dimostra l'avanzamento ordinario o l'idoneità alla pubblicazione. Questo presupposto va verificato sui confini effettivi di scrittura del processo, inclusi gli effetti di startup. Il Job Object non attribuisce da solo isolamento di filesystem o rete.

La pubblicazione ordinaria rimane vincolata al padre originale, all'uscita originale verificata, alla chiusura UI, alla ritenzione esatta del permesso e all'archivio verificato. L'esito incerto della rinomina o del rilascio è riconciliato sotto i controlli R4 esistenti, senza reinviare il comando. Se la regola di prodotto richiede invece zero effetti anche nella directory di lavoro dal momento esatto in cui il padre termina, il candidato attuale non soddisfa quella regola. Il caso con cancellazione ritardata è il controesempio da preservare.

## Domande da chiudere in revisione

1. Il requisito di confine vieta anche un effetto transitorio nella directory isolata dell'operazione dopo la morte del padre, oppure il perimetro sopra è ammissibile per il solo probe senza immagini?
2. Quale evidenza sul canale nativo e sui confini effettivi di scrittura deve accompagnare la cattura originale prima di una richiesta di autorizzazione alla produzione?
3. Quali test dentro o attorno a CreateProcessW sono necessari per la garanzia che si decide di dichiarare? Il dossier già distingue i casi prima/dopo dalle interruzioni durante la chiamata.

Nessuna approvazione operativa, ammissione canonica o esecuzione PixInsight è stata richiesta.
