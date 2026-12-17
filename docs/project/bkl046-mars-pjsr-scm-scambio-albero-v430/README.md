# BKL-046 — Conservazione della sonda durante la transizione SCM

Il componente v430 sposta la sonda verificata in una cartella di custodia e colloca il bootstrap nel percorso atteso dal servizio. Le due rinomine NTFS utilizzano MoveFileExW senza sostituzione o copia tra volumi. Prima, tra e dopo le rinomine sono controllati l'identità delle directory, l'intento della transizione e lo stato di disabilitazione del servizio. Il chiamante amministrativo deve tenere il blocco e impedire la sostituzione della directory padre.

Su DSG-Shared, un caso positivo ha conservato i byte e l'identità NTFS della sonda. Sei casi negativi hanno lasciato integri gli originali, comprese due interruzioni tra le rinomine. In caso di interruzione, la procedura lascia i file nella posizione osservabile e rifiuta il ripristino automatico. Le rinomine sono reali su una replica locale; lo stato SCM è simulato. Il passaggio completo richiede ancora la verifica della sonda effettiva, delle ACL amministrative e dell'albero collocato prima dell'abilitazione.

Nessun servizio di produzione modificato, nessuna ammissione R4 e nessuna esecuzione PixInsight.

