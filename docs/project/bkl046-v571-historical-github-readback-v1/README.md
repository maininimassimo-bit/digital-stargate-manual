# BKL‑046 · Verificatore di consegna storica v571/v1.146

Il verificatore rilegge una consegna esistente su GitHub. Controlla l'identità e la visibilità del repository, l'accesso osservato, gli identificativi di release e asset e l'impronta dell'archivio scaricato. Il verificatore storico fissato rilegge il JSON da 1.153.824.341 byte e confronta 20 oggetti del publisher, sei dipendenze e cinque file di controllo. Il PDF o il riepilogo descrittivo della consegna non sono ingressi accettati. La ricevuta viene emessa dopo aver ricontrollato l'accesso e i metadati dell'asset.

La prova offline usa la capsula storica archiviata su H: e un trasporto simulato. Il caso valido verifica gli oggetti e i controlli. I nove casi negativi verificano repository pubblico, destinatari difformi, asset mancante o duplicato, identificativo o digest errato, byte alterati e modifiche di metadati o destinatari durante la lettura. Le prove simulate non attestano una consegna remota.

Il candidato privato esaminato aveva zero release al momento dell'ispezione. Rimane da acquisire la decisione di distribuzione della capsula mista per i byte esatti dell'archivio, comprensiva del JSON e dei contenuti incorporati, dell'uso previsto e dell'audience. La precedente ricognizione del corpus copre 141 sezioni e 708 rapporti, con perimetro di distribuzione ancora aperto. Il verificatore esegue richieste di sola lettura. Nessun asset è stato caricato. [Condizioni dell'archivio ESA](https://www.cosmos.esa.int/web/esdc/terms-and-conditions)

Gli argomenti di verifica sono repository, ID repository, ID release, ID asset, impronta dell'audience, verificatore storico e percorso nuovo della ricevuta. Il comando di ispezione riporta il conteggio delle release e degli asset corrispondenti senza scaricare la capsula. Il comando di verifica è destinato a una consegna esistente. Il programma conserva separati l'incremento v571 e la baseline scientifica finale.

## Perimetro della capsula intermedia v1.171

La rilettura dallo storage H verifica una capsula da 103.445.718 byte e il JSON interno da 3.030.957.683 byte. I 242 campi principali e la terminazione del file occupano 243 intervalli contigui, con estremi e SHA-256 per ciascuno. Le due letture della v1.171 concordano a livello di intervallo.

La rilettura della v1.146 e della v1.171, ignorando solo gli spazi di sintassi fuori dalle stringhe, individua 116 campi con sequenza identica, 25 campi comuni con sequenza diversa e 101 campi presenti solo nella v1.171. Nessun campo principale storico è assente nella v1.171. Le differenze possono includere il diverso ordine o la diversa rappresentazione dei dati JSON.

| Riscontro | SHA-256 |
| --- | --- |
| BKL046-v1171-perimetro-consegna-v1.zip | 167769d7c2c7b2f1950a71cc42d548ca079e3c4741f6b7a83edd6d1d1735d025 |
| Riepilogo del perimetro | 969142e4c8da3746dd9c92b2576c4b9b429e75ee8a240e96a9b59ce476589c40 |
| JSON interno v1.171 | 65511eaafd15af1ea7c7f07cdd90d7947d622b6d6f88b31f022e9ac2399c4c0d |

Il riepilogo consente di riprendere la verifica di provenienza dei contenuti annidati per intervalli esatti. La decisione di distribuzione e la rilettura integrale da GitHub restano aperte. Le capsule e i manifest di dettaglio sono custoditi localmente.

### Riferimenti Gaia nella v1.171

Sette campi principali che contengono Gaia nel nome sono stati riletti dagli intervalli fissati. La scansione dell'intero JSON di 3.030.957.683 byte ritrova tutte le 13 impronte dei file GaiaXPy già identificati nella capsula storica, con 98 occorrenze in quattro campi. Per i prodotti ESA DR3 ritrova tre delle quattro impronte conosciute, con 13 occorrenze in tre campi. Le corrispondenze attestano riferimenti testuali e lasciano aperta la verifica dei contenuti incorporati.

La licenza della revisione GaiaXPy è stata riletta byte per byte. Il software è documentato separatamente dai dati ESA, per i quali si mantiene la precedente evidenza di licenza e attribuzione. La verifica del perimetro misto della v1.171 e l'autorizzazione alla consegna integrale restano aperte. [Licenza della revisione GaiaXPy](https://github.com/gaia-dpci/GaiaXPy/blob/349e9a435d81de50b4c09bc4afb14548acc2c9ac/LICENSE) · [Testo CC BY-NC 3.0 IGO](https://creativecommons.org/licenses/by-nc/3.0/igo/)

| Riscontro | SHA-256 |
| --- | --- |
| BKL046-v1171-fonti-Gaia-v1.zip | 34bb203437222c98acb7c564141c6cf9057bb14cc537e884326aa963d638f30e |
| Riepilogo dei riferimenti | 152ddfe5d7b3035ef5deac17fd92e2901b275d16b6000adfc28c5379552b7dbc |

Le due scansioni coincidono byte per byte. Le capsule e i rapporti di dettaglio sono custoditi localmente.

### Rilettura delle unità con riferimenti Gaia

Le 111 occorrenze sono state ricondotte a 21 unità del manifest di distribuzione v1.171, che contiene 2.953 unità. Sono stati riletti e verificati 8.564.222 byte in 18 rapporti incorporati e tre sezioni. Venti unità avevano già una segnalazione e una va aggiunta alla revisione di provenienza.

Nelle 21 unità, il confronto con i file sorgente conosciuti ha trovato zero corrispondenze esatte nelle rappresentazioni UTF-8, Base64 e array di byte esaminate. La verifica lascia aperte le rappresentazioni diverse, i contenuti derivati e l'autorizzazione alla distribuzione. Il numero di unità con approvazione alla distribuzione e il numero di chiusure scientifiche restano entrambi a zero.

| Riscontro | SHA-256 |
| --- | --- |
| BKL046-v1171-gaia-unita-v1.zip | 0897fa794e93f3e6df5ed036b941ef5904a9156d51459227eed7e992c5ca289b |
| Riepilogo delle unità | 8d6857913d86f8510e8a32218875dd7e3654378c12f2970a15fc6336201ba162 |
| Manifest delle unità | bf8c953f16e73edeba21e72b3c8ce076cf126a92d18f40b5e5854a86751a73c1 |

La replica offline ha prodotto gli stessi byte. L'archivio di verifica e le evidenze per singola unità sono custoditi localmente.

Il supplemento di revisione v2 è stato archiviato con SHA-256 `94822b069b7ffec4e51740697619519ca5b400a58fa3531a8552db17351269ea`. Corregge la serializzazione JSON della v1 e mantiene le impronte del manifest e della mappa di revisione originali.

La rilettura della singola unità aggiunta ha identificato un inventario di 163 coppie percorso–SHA-256 per file sorgente e configurazioni del client. Dodici coppie coincidono per percorso e impronta con il repertorio GaiaXPy già verificato. L'inventario contiene le impronte, e il suo schema campionato per tutte le righe contiene solo percorso e SHA-256. Questa rilettura riguarda il rapporto incorporato. Il rapporto originale recuperato dallo storage H ha l'impronta registrata nella capsula e coincide con il rapporto incorporato dopo il parsing. Per tutte le 163 voci, il SHA-256 è stato ricalcolato sia dai membri dell'archivio della revisione sorgente fissata sia dai membri dell'archivio del client isolato. Tutte le 326 letture coincidono con le impronte del rapporto. Sono state rilette anche la copia archiviata del rapporto e la ricevuta `pip`. Il riscontro locale di verifica ha SHA-256 `a52a9c5fda540636a352e8d652478cbbedbdc562508a78009d45b1f9044ddc8f`. L'autorizzazione alla distribuzione integrale resta aperta. Il riscontro locale di classificazione ha SHA-256 `8f305e33a19f79e030679eb71600e75b5ad196f4851eecf9b411f775f9561a59`.

### Provenienza PJSR nella v1.171

Il testo storico della licenza PJSR coincide byte per byte con LICENSE alla revisione `0d6a9111b99e1aa9e2433d6b5614295eec152878` (versione 2.0.1). Il testo ufficiale 3.0 è stato riletto separatamente alla revisione `1c3c98ec43e7eb9e04ec29f1674f6a89b5397742`. Le due revisioni hanno impronte diverse e rimangono associate ai rispettivi byte. [Licenza 2.0.1 alla revisione fissata](https://gitlab.com/pixinsight/PJSR/-/blob/0d6a9111b99e1aa9e2433d6b5614295eec152878/LICENSE) · [Licenza 3.0 alla revisione fissata](https://gitlab.com/pixinsight/PJSR/-/blob/1c3c98ec43e7eb9e04ec29f1674f6a89b5397742/LICENSE)

La scansione ha riletto tutti i 3.030.957.683 byte del JSON. Ha trovato 155 menzioni letterali dei nomi `CryptographicHash.jsh` e `DataType.jsh`, distribuite in otto unità. Nel perimetro delle due licenze e delle due copie installate dei file, la scansione non ha trovato i quattro contenuti integrali nelle rappresentazioni provate. Le menzioni richiedono comunque una verifica di contesto. Tre unità senza segnalazioni precedenti sono state aggiunte al supplemento di revisione. Sono distinte dall'unità GaiaXPy già segnalata.

Il confronto è limitato ai file fissati e alle rappresentazioni esatte cercate. Restano aperti i frammenti, i derivati e l'associazione di tutto il materiale alla propria versione e licenza. Nessuna decisione di distribuzione è stata emessa. Le due scansioni coincidono byte per byte.

| Riscontro | SHA-256 |
| --- | --- |
| Rapporto di scansione | 7f56b0ce2256809f95ecb774c9dccc55b7769a75a4b8b45fb001bda96e054914 |
| Supplemento di revisione PJSR | dbbb0c0282b1014b6b2eaa80eb1786aa5fec36858e598b9fef0490852f443010 |
| Archivio delle verifiche su H | 9cb89e3bfe7248abaa65fd55f886ce298e30ff84878417d69f76dc8111dc59bf |

La rilettura strutturata di otto unità ha verificato 72.908.222 byte e riclassificato tutte le 155 menzioni. Di queste, 149 sono valori in liste `includes` e sei compaiono in altri campi testuali. Non sono emerse direttive `#include` nel formato cercato né corrispondenze con le 40 sequenze di tre righe significative fissate dai due file installati. La ricerca ha coperto sia le singole stringhe sia le sequenze distribuite tra elementi di una lista. La replica è identica byte per byte.

Il risultato circoscrive la verifica a queste menzioni e alle sequenze provate. Le tre unità aggiunte restano in revisione e l'autorizzazione alla distribuzione integrale resta aperta.

| Riscontro | SHA-256 |
| --- | --- |
| Rapporto di contesto e replica | 1ab8a99398a7358fbd1ef5548d27b1dfd0a65bfaa55fee9baef60a1269415cc1 |
| Archivio della rilettura su H | b425307617ffaa0b84db80c4307ff9598cb4b8eaef3bf8c57fdc383ddcdcf30a |
