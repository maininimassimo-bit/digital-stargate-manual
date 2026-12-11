# BKL‑051 · Durata PREPARE del piano M51

Il materiale fissato per M51 impone 240 secondi. Il launcher precedente richiedeva 3.600 secondi sia all’ingresso sia nella sequenza. Il padre Python avrebbe poi richiesto una durata identica a quella del piano e dell’autorizzazione di ambito. Le due condizioni rendevano impossibile avviare PREPARE per il materiale M51.

I due moduli candidati mantengono il limite esistente di 3.600 secondi. All’ingresso confrontano la durata del descrittore con i file del piano e dell’autorizzazione già riletti per impronta. Controllano anche che l’autorizzazione riporti l’impronta del piano. Le divergenze si fermano prima di configurare l’operatore. La verifica delle firme a valle resta necessaria.

Il collaudo usa il modulo storico per riprodurre il rifiuto dei 240 secondi e file di prova separati per la variante corretta. Un testimone simulato riceve STATUS e PREPARE e rifiuta PREPARE. La sequenza si arresta prima di START e rifiuta il riutilizzo. I moduli vanno inclusi nel prossimo congelamento con le impronte Node e del padre Python aggiornate, poi sottoposti ad ARB e RQ nell’insieme risultante.
