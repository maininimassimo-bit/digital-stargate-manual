# Firma MARS/ZTF R3 in Sessione 0 su DSG-Shared

Il collaudo ha avviato quattro servizi Windows temporanei con account virtuali distinti e SID ristretti. Per ogni servizio ha eseguito due fasi separate, commissioning della chiave DPAPI CurrentUser e firma della ricevuta. Tutti gli otto avvii e le relative uscite SCM sono riusciti. Il worker controlla Sessione 0, SID del chiamante e token ristretto prima di eseguire le operazioni. ARB, RQ, deployment e operatore hanno pubblicato quattro ricevute nello stesso lotto. Il riscontro conserva le loro impronte.

La prova ha usato un commento simulato e chiavi effimere. Le ricevute non sono state presentate a una prova nativa. Sono stati rimossi i quattro servizi, le ricevute, i blob sigillati e la directory temporanea. La configurazione e lo stato osservati dei servizi canonici coincidevano prima e dopo. Nessuna ammissione R4 e stata richiesta.

L'installatore incluso e per una replica su DSG-Shared e usa una directory Lab nuova. Il preflight senza modifiche e stato eseguito con PlanOnly. Per un'esecuzione ulteriore occorre verificare la copia dell'installatore e usare PowerShell Windows con token amministrativo. Il commento Owner e la qualificazione della configurazione canonica rimangono separati dal riscontro di replica.
