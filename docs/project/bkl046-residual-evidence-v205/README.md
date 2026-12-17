# BKL-046 · Verifica delle approvazioni del launcher Drizzle

Il verificatore usa la radice di fiducia fissata dal launcher. Controlla firme Ed25519 con chiavi distinte per ARB, RQ e deployment. I verbali devono approvare lo stesso soggetto sulla VM. RQ deve riferirsi al digest esatto di ARB. Il deployment deve fissare entrambi i verbali, il provider interattivo e il manifest del coordinatore.

Due serie con chiavi di prova distinte hanno dato lo stesso esito su dodici scenari. Sono stati respinti soggetto diverso, ruolo riutilizzato, firma estranea, verbale alterato, revisione negativa o scaduta, riferimento ARB errato e deployment assente, fuori host o per altro provider. La sostituzione della radice di fiducia è stata respinta.

La radice effettiva deve essere provisionata e fissata nel pacchetto esatto. Il verificatore va collegato al launcher e all'osservazione della prenotazione canonica. Nessuna approvazione reale, prenotazione o esecuzione PixInsight è attestata da questo test.
