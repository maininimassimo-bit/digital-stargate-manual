# BKL-046 · Preflight delle firme della sonda MARS/ZTF

Il modulo ricava dai file le quattro impronte per il soggetto canonico ZTF_ORIENTATION_SUBJECT_V1. La fiducia deve arrivare con un'impronta attestata esternamente. Il bridge effettivo verifica firme, collegamenti e validità temporale con i soli comandi configure e shutdown. In questo passaggio la prenotazione R4 e il consumo del mandato rimangono esclusi.

Su DSG-Shared il collaudo ha usato il binario PixInsight installato, il manifest R4 canonico, gli ingressi FITS congelati tramite il loro piano e il manifest del bridge come ingresso di prova del pin launcher. Ha accettato la catena generata con chiavi di prova e ha respinto fiducia estranea, soggetto alterato, launcher divergente, riferimento ARB errato in RQ e iscrizione scaduta. La cartella dei claim è rimasta vuota. Nessuna lettura del registro, ammissione o esecuzione PixInsight.

Il launcher integrato dovrà passare al preflight il proprio manifest revisionato, ricontrollare il materiale sotto custodia durante il passaggio al controller e usare le firme operative per questo soggetto. Il collaudo non approva un avvio reale.
