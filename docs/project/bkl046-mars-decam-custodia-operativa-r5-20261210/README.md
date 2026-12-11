# Custodia delle iscrizioni e delle azioni DECam R5

L'installazione inattiva crea due directory NTFS distinte per il consumo dei mandati. Il launcher può creare le iscrizioni e l'operatore può creare i record delle azioni. L'altro processo ha accesso in lettura. Il verbale associa a ogni directory le identità osservate da Python e Node. Il launcher verifica queste identità prima di consumare l'iscrizione.

Su DSG‑Shared, la replica ha verificato i permessi dei token ristretti e la corrispondenza tra le due rappresentazioni del seriale del volume, insieme al numero del file e alla data di creazione. Ha respinto lo scambio delle identità delle directory e il riuso della stessa iscrizione. Il lettore Python ha accettato il record scritto da Node e le identità del verbale.

La verifica è avvenuta in replica. Il pacchetto completo con i nuovi ingressi va ancora sottoposto a revisione e provato nel percorso elevato.
