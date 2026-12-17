# Osservatore interattivo per la replica SCM R3

L'osservatore prepara un endpoint Windows con DACL ristretta e lo mette in ascolto prima di conoscere il PID dell'emittente. Accetta il frame del controller solo se corrisponde al nonce e contiene PID, ora di creazione e Sessione 0. Poi verifica ancora tramite SCM l'ImagePath, il SID del servizio previsto e il processo vivo prima di leggere richieste sul canale. L'osservatore usa la chiave DPAPI della propria sessione interattiva e il verificatore dei permessi R3. Il controller passa l'intero frame di identita, insieme al nonce e all'impronta dell'ImagePath.

Sette controlli su DSG-Shared includono un listener Windows reale con la DACL ristretta, un frame nominale e il rifiuto di un nonce, pin o sessione diversi. Il test non ha aperto una finestra e non ha collegato un servizio. Resta la prova combinata con i processi effettivi, il testimone grafico e le tre richieste della stessa prenotazione di replica.
