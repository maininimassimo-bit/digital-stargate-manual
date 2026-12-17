# BKL-046 · Ingresso SCM della sonda MARS/ZTF

Il dispatcher riconosce il servizio Windows previsto e richiede il suo token ristretto in Sessione 0. La preparazione associa la configurazione firmata, gli handle del tentativo R4, il SID di logon e il consumo persistente prima della consegna dei parametri all'emittente. Una richiesta di stop interrompe la successiva convalida dell'autorità.

Il collaudo ha osservato il rifiuto del token interattivo e il codice Windows 1063 quando si tenta il dispatcher fuori dal gestore dei servizi. In replica ha passato la configurazione al testimone, rifiutato il logon difforme e impedito che il medesimo tentativo venisse riaperto dopo la cancellazione. Il test di collegamento usa firme temporanee e replica R4, e lascia chiuso PixInsight.

Il servizio esistente resta disabilitato. Il candidato richiede la revisione indipendente, un caricatore protetto per i moduli eseguiti con Python isolato e una qualifica end-to-end con token di servizio in Sessione 0, canali effettivi e politica firmata.
