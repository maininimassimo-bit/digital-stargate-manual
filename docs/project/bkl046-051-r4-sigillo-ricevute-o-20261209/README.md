# Passaggio delle ricevute F06 alla sola lettura su O:

Il collaudo si svolge in una directory temporanea sul volume O: di DSG‑Shared e invoca la custodia del candidato R4 senza modificarla. Il ruolo scrittore apre il payload in scrittura e mantiene l’handle. Il verificatore della custodia si ferma con Win32 32. Dopo la chiusura dell’handle, la verifica riesce e il proprietario di prova applica la DACL che riduce i due ruoli alla lettura.

Il precedente scrittore e il lettore riescono a leggere il payload. Windows restituisce Win32 5 a entrambi per scrittura del payload, aggiunta di un file nella cartella e modifica della DACL. Il verificatore R4 rilegge la stessa prova d’archivio dopo il passaggio. Una scrittura ordinaria nella cartella sorella riesce.

La prova usa SID ristretti di collaudo e il proprietario della replica. Rimangono da qualificare il servizio che applicherà la transizione, il recupero di una transizione interrotta e il mandato sul namespace canonico. Nessuna scrittura nell’archivio operativo e nessuna richiesta di ammissione.
