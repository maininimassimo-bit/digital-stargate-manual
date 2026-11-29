# BKL-046 — Richiesta di revisione IGAPS v4

Soggetto SHA-256 8aaa0f1a7ab615c64fcf8ef78b68fbb8c424ac52ca02705d99ac64407d165520. Operazione BKL046_IGAPS_NATIVE_BILINEAR_DSG_SHARED_001. Ambiente DSG-Shared, PixInsight build 1719 e coordinatore R4 canonico.

Il padre seleziona una sola finestra visibile, con barra del titolo e priva di finestra proprietaria, del PID originale. Il titolo rimane un dato osservato durante la lettura della console. Non è un parametro di selezione. La cattura e la chiusura rilleggono identità e custodia. Se compaiono più finestre candidate, il padre si ferma senza acquisire o chiudere alcuna finestra.

## ARB

- Verificare le impronte dei componenti e parentesi di autorizzazione fra avvio, pubblicazione del ticket, storage, acquisizione, chiusura, deposito e rilascio.
- Verificare che l'assenza, l'ambiguità e il cambio della finestra impediscano l'avanzamento e conservino i record R4.
- Valutare il timeout del primo messaggio, la lettura della console Qt e la chiusura normale sulla build 1719 come condizioni da verificare durante una prova ammessa.
- Verificare che un fallimento successivo alla creazione del figlio resti trattenuto e che l'emissione della ricevuta non dichiari una chiusura scientifica.

## RQ

- Legare la valutazione allo stesso soggetto e all'impronta della ricevuta ARB.
- Accertare che i risultati WinForms e le evidenze BKL-051 siano trattati secondo il loro perimetro. Il collaudo di replica usa ticket applicativo, sigillo e riscontro del deposito simulati.
- Verificare che il protocollo di prova contempli stesso processo e stessa prenotazione fino all'uscita normale, confronti numerici completi e rilettura verificata dei due archivi.

Le ricevute autentiche devono provenire dai ruoli previsti e usare un'ancora di fiducia verificata. Questa richiesta documenta una candidata da revisionare. L'eventuale avvio richiede le due approvazioni, i record di autorizzazione operativa e l'ammissione R4.