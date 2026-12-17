# BKL-046 — Ripresa a invio singolo della sonda MARS

Il candidato v469 vincola il tentativo originale al boot, all'identità NTFS dell'intento e al contenuto. Verifica gli 800 file della sonda, i 14 componenti amministrativi, configurazione e stato SCM, assenza di trigger, assenza di azioni automatiche e ACL del servizio. Durante i controlli trattiene l'intento sotto blocco amministrativo e rilegge gli originali R4 sotto blocco canonico. Il blocco canonico viene rilasciato prima di misurare i diritti effettivi del servizio.

ARB ha approvato l'ispezione del candidato v469 e ha riprodotto un difetto nel ramo di ripresa. Dopo il segnale di disponibilità e durante i controlli, l'osservatore poteva terminare. Il candidato v470 ricontrolla l'osservatore e la scadenza dopo i controlli, prima della creazione esclusiva del marcatore e immediatamente prima del comando SCM. Se il marcatore esiste, la procedura rifiuta ulteriori avvii. Il collaudo deterministico verifica il guasto prima del marcatore, il guasto dopo il marcatore e il caso nominale con invio simulato.

L'ispezione amministrativa v469 è stata annullata da Windows all'elevazione, prima dell'avvio del processo elevato. I risultati qui pubblicati riguardano il collaudo locale e le interrogazioni SCM in lettura del token ordinario. La prova della sonda in sessione 0 e l'eventuale ammissione R4 per PixInsight restano distinte.
