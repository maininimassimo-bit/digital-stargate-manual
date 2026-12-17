# BKL-046 MARS/ZTF — custodia e permesso dello script generato

L'assemblatore produce uno script per la prenotazione. Il padre lo crea una sola volta nella stessa directory del mandato, del piano risolto e della libreria PJSR. Custodisce i quattro handle fino all'uscita del processo originale. Il permesso START_NATIVE vincola sia la libreria PJSR e il piano già confermati sia l'impronta dello script generato. In un banco separato, l'autorità respinge un permesso correttamente firmato che indica un altro script.

La replica R4 usa un processo testimone con lo stesso PID sulle pipe di conferma e di elaborazione. Prima di aprire la prima pipe il testimone rilegge l'impronta dello script e degli altri tre file. Per il caso nominale il lettore della ricevuta riporta la stessa impronta. La firma preavvio impiega una chiave Ed25519 effimera. L'host PJSR e gli stadi scientifici appartengono al laboratorio. PixInsight rimane chiuso.

Lo ZIP contiene la replica, i banchi di custodia e autorità e i riscontri. Il commit GitHub pubblica il delta sulla replica 62c625188d1a3cfcf9941640f43a16a3d2826ef8. Restano da qualificare gli hook PJSR di produzione e SCM, revisionare il launcher completo e ottenere l'ammissione R4 per la prova scientifica.
