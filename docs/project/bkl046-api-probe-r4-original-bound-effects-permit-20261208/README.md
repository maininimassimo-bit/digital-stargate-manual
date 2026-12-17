# API-probe R4 · Permesso legato alla custodia e al processo originale

Su DSG-Shared, custode R18 R2, padre Python originale e processo testimone Node operano come processi Windows distinti. Il custode passa al padre il duplicato del lock tramite il normale BIND_ORIGINAL. Il padre mantiene aperti la directory di lavoro, il candidato generato e i tre record di replica. Prima della pubblicazione ricontrolla la custodia, il PID e il FILETIME dall'handle originale Node, l'identità della directory, i byte del candidato e i record. Il testimone Node interpreta il candidato con una replica delle API PJSR.

| Caso | Permesso pubblicato | Invocazioni del corpo testimone |
| --- | --- | ---: |
| Identità integra e custode vivo | Sì | 1 |
| FILETIME del figlio difforme | No | 0 |
| Custode perso prima della pubblicazione | No | 0 |
| Custode perso dopo la pubblicazione, prima dell'esecuzione dello script | Sì | 1 |

Il banco ha verificato l'uscita dallo stesso handle Node e ha conservato i tre record della replica senza ricevuta di rilascio. Il quarto caso fissa il limite operativo del permesso: una volta pubblicato, il testimone lo consuma anche dopo la perdita del custode. La variante non risolve la revoca successiva alla pubblicazione e resta da decidere la semantica accettata in revisione. Il banco non qualifica i token o le ACL del servizio di produzione, la sessione PJSR, né il launcher completo. La prova non avvia PixInsight e non richiede ammissioni canoniche.

Ripetere su DSG-Shared con Python, Node, una directory di prova locale O: e un file di destinazione assente.

    python -I -S -B collauda.py percorso-node.exe O:\dsg-shared-runtime-v3 replica.json

Fonti, testimone e rapporto sono nell'archivio. I valori effimeri non sono conservati. [Prototipo del permesso](../bkl046-api-probe-r4-pre-effects-permit-20261208/README.md)
