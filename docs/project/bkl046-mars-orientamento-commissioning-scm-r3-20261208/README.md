# Commissioning dei quattro ruoli nello scenario SCM R3

Il worker di replica ha due fasi distinte. La prima genera una chiave effimera in DPAPI CurrentUser e una prova firmata che lega nonce, ruolo, servizio e impronta cifrata. La seconda riapre la chiave e firma la ricevuta prevista per quel ruolo. Entrambe le fasi mantengono il requisito di un token di servizio ristretto in Sessione 0. I nomi e le posizioni consentite sono riservati alla replica.

Il preparatore crea i descrittori solo dopo avere verificato le quattro prove pubbliche. Il collaudo ha esercitato commissioning, assemblaggio ed emissione su DSG-Shared con il token ordinario e quattro chiavi effimere. La verifica del ramo di avvio SCM ha esercitato la selezione delle due fasi senza avviare servizi. Restano da verificare la configurazione reale dei quattro servizi e il passaggio fra provisioning e firma sotto le loro identita effettive.
