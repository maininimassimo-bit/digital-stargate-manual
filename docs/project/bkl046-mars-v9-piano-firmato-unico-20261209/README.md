# BKL-046 MARS v9, piano unico verificato dall’installatore e dal bootstrap SCM

Il test usa i byte effettivi del bootstrap e il manifesto integrato da 59 file. Quattro chiavi effimere firmano sia i pacchetti operativi del piano sia le ricevute e il mandato d’installazione. L’installatore controlla l’ImagePath e il bootstrap legge gli stessi byte del piano, con le quattro impronte estratte dal riscontro del verificatore d’installazione.

Il piano valido raggiunge il confine del dispatcher. Una sostituzione del piano senza ricalcolare l’ImagePath viene respinta dal verificatore d’installazione. Una firma del mandato operatore volutamente corrotta, inserita in un secondo piano con ImagePath e mandato d’installazione validi per i nuovi byte, viene respinta dal bridge nel bootstrap prima di SCM. La directory di consumo di prova resta vuota.

Il coordinatore della proposta è di replica. Il test termina prima della chiamata a SCM e non installa il servizio, non richiede ammissione e non avvia PixInsight.
