# BKL-046 — Installazione e primo collaudo della sonda MARS
           
Su DSG-SHARED il pacchetto amministrativo della sonda MARS è stato installato e i 14 componenti riletti. ARB e RQ hanno approvato indipendentemente il singolo collaudo controllato della sonda con il controllo del privilegio prima della registrazione. Il collaudo ha superato quel controllo e SCM ha registrato il servizio ad avvio manuale.
           
Il preflight dell'osservatore ha interrotto l'operazione prima del comando di avvio. SCM ha restituito servizio fermo, PID 0 e codice Win32 1077. La diagnostica elevata in sola lettura ha riprodotto il rifiuto PJSR_OBSERVER_SERVICE_STATUS. L'osservatore richiede zero anche al primo controllo di un servizio appena registrato e mai avviato.
           
L'intento originale è presente. Le ricevute di dispatch e terminale sono assenti. La prenotazione R4 MARS esistente resta trattenuta e l'impronta di active.json è invariata. PixInsight è rimasto chiuso. Il collaudo della sonda in sessione 0 e la prova scientifica MARS restano da eseguire.
           
La correzione candidata deve accettare 1077 esclusivamente nel controllo iniziale dello stato fermo prima di ogni transizione osservata. La ripresa richiede una revisione indipendente della verifica dello stato e del riuso dell'intento originale, senza ricreare il servizio o alterare il registro R4.
