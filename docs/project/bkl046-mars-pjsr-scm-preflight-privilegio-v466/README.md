# BKL-046 — Verifica del privilegio prima della registrazione della sonda

Il wrapper v466 usa l’installatore e il manifest v465. Esegue il controllo SeDebugPrivilege come prima operazione dopo che la custodia ha verificato i file amministrativi. Il controllo abilita il privilegio solo sul token del thread di Windows PowerShell 5.1, verifica che sia effettivamente disponibile e rimuove il token prima di proseguire. Il controllo Python dopo la registrazione resta attivo per confermare anche il contesto dell’osservatore effettivo.

Sul token ordinario il controllo ha restituito Win32 1300 e il thread non ha conservato il token impersonato. Un privilegio disponibile nel token ordinario ha fornito il controllo positivo del meccanismo. Il parser di Windows PowerShell 5.1 ha verificato l’ordine nel wrapper. Inspect ha letto gli 800 file della sonda senza registrarla. Il token amministrativo e l’avvio reale in Sessione 0 restano da qualificare.

