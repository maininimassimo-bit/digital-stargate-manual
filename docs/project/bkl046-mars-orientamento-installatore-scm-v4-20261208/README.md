# Installatore SCM di replica R3 v4

ARB ha bloccato la campagna di interruzioni della v3. La v4 consente il checkpoint successivo a StartService solo con esito zero e conserva un record che lega il servizio osservato alla richiesta. Ogni stato incerto conserva il journal. Prima del cleanup normale, il controller verifica anche l'assenza di tutti i nomi di servizio attribuibili al lotto, inclusi quelli che potrebbero non essere entrati nell'elenco in memoria.

Ogni campagna ha una directory distinta per nonce. La directory comune viene verificata e resta sul sistema. I dati dei singoli lotti sono protetti dalle rispettive ACL. La conservazione di un lotto interrotto consente una nuova campagna con un nonce diverso senza rimuovere quel lotto.

PlanOnly ha verificato 17 sorgenti e compilato entrambi i componenti Windows. Nessun servizio e stato avviato con questa versione. Sono ancora richiesti la pre-revisione ARB e il collaudo con interruzioni effettive.
