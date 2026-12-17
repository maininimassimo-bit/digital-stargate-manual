# BKL-046/BKL-051 — correzione ARB del binding comune

Il primo verificatore accettava impronte identiche per il coordinatore e il soggetto F06 quando il manifesto e le firme concordavano. Il nuovo controllo impone che le impronte siano distinte. Il nuovo caso negativo ricalcola soggetto, entrambe le firme, collegamento RQ e impronta CURRENT sui valori uguali. La v2 rifiuta questi byte con R4_COMMON_SUBJECT_COLLISION.

Il verificatore conserva copie private dei file letti e restituisce nuove copie soltanto per i file verificati. Le prove alterano sia il buffer di ingresso sia una copia restituita e confermano che la lettura successiva conserva i byte verificati. I campi richiesti devono inoltre comparire come chiavi distinte.

Le due esecuzioni dei 16 riscontri coincidono e usano chiavi temporanee. Resta da integrare il verificatore nei due launcher chiusi, attestare i pin operativi e collaudare l'identità fisica del registro e del blocco. Nessun accesso allo stato canonico, nessuna ammissione e nessun avvio PixInsight.