# BKL-051 F06 — Congelamento con invocazioni concorrenti

L'ingresso conserva la directory deterministica per impronta di attestazione. La crea in modo esclusivo prima di scrivere il pacchetto. Una seconda invocazione rilegge l'eventuale ricevuta completa. Se la ricevuta non è presente, conserva la directory per l'ispezione senza costruire un secondo pacchetto. Pubblica la ricevuta completa con rinomina sullo stesso volume.

Su DSG-Shared, due processi Node in replica NTFS hanno preparato un unico pacchetto da 148 file verificati. La riesecuzione lo ha riletto e riusato. Il collaudo ha anche preservato una pubblicazione interrotta e respinto un pacchetto alterato. L'ingresso reale ha riletto la PR #659 e attende ancora il marcatore del titolare. Nessun pacchetto di produzione e nessuna ammissione sono stati richiesti.
