# BKL-051 F06 · Replica con il runtime corrente della VM

Il replay ha verificato le impronte degli archivi v10 e del firmatario su K: fisico. La copia semplice del bootstrap ha respinto la directory del ledger della replica con F06_DEPLOYMENT_POLICY_LEDGER. Dopo aver rigenerato il pacchetto di prova con un ledger dedicato tramite il congelatore originale, hanno superato la replica 34 controlli del launcher e 9 del firmatario. I test del firmatario usano evidenze Qt archiviate e il verificatore grafico v7.

Il manifest rigenerato conserva il pin del Python storico, assente nella VM. Il Python corrente è stato usato dai test, che non qualificano il bootstrap operativo con questo interprete. Per la produzione occorrono il riallineamento del bootstrap all'interprete effettivo, un nuovo soggetto revisionato e i vincoli operativi prima dell'ammissione R4. Nessuna nuova ammissione; il file active.json ha mantenuto la stessa impronta.
