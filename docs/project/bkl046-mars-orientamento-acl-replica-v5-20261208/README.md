# Verifica delle ACL di replica R3 v5

La lettura amministrativa della replica v4 interrotta prima della registrazione ha localizzato ZTF_INSTALL_DIRECTORY_ACL sulla radice del lotto. Le quattro regole dei SID dei servizi avevano gli stessi campi e lo stesso numero di occorrenze. Windows le aveva riportate in un ordine diverso. L'ACL del padre comune coincideva esattamente.

La v5 confronta proprietario, flag del descrittore e multinsieme delle regole binarie, esclusivamente per DACL protette con ACE Allow esplicite. Rifiuta Deny, eredita e qualsiasi modifica a SID, maschera, flag o numero di occorrenze. Le verifiche di identita e DACL conservate al momento della creazione, usate prima della rimozione, restano vincolate al descrittore effettivamente letto. Non sono stati aggiunti diritti.

Otto controlli Windows hanno riprodotto il caso osservato e i rifiuti. PlanOnly ha verificato 18 sorgenti e compilato gli helper. Questa versione non ha ancora avviato servizi. Restano il riesame ARB del delta e i due checkpoint di interruzione pendenti.
