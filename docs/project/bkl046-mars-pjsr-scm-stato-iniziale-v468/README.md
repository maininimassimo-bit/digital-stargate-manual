# BKL-046 — Correzione del primo campione SCM della sonda MARS

Il primo collaudo si è fermato dopo la registrazione e prima di inviare l'avvio. Il servizio su DSG-SHARED è ancora STOPPED con Win32 1077. Microsoft definisce 1077 come assenza di tentativi di avvio dal boot corrente.

Il candidato accetta quel valore soltanto con servizio fermo, tipo atteso e codice specifico zero. Durante l'attesa lo accetta solo se anche il campione iniziale vale 1077 e finché non compare START_PENDING o RUNNING. Se il valore passa da 1077 a zero mentre il servizio risulta già fermo, il candidato rifiuta il tentativo per mancanza di un campione RUNNING. L'identità viene acquisita esclusivamente su un PID RUNNING. Per stato e uscita finali resta richiesto zero.

La prova su DSG-SHARED ha usato stati SCM simulati e processi testimone reali, con uscita zero e con uscita non zero. Sono stati rifiutati 1077 dopo START_PENDING, 1077 su stati diversi da STOPPED, 1077 come stato finale e il passaggio a STOPPED zero senza campione RUNNING. Il programma ha rilevato invariati lo stato SCM reale e l'impronta di active.json. Nessuna prova del servizio in sessione 0 o ammissione R4.

## Condizioni per riprendere la messa in servizio

Il solo osservatore è candidato. Un esecutore di ripresa deve vincolare il boot corrente, il servizio registrato e fermo con 1077, l'impronta e l'identità dell'intento già esistente, l'assenza di dispatch, terminale e risultato e i record R4 invariati. Deve verificare i file installati, l'ACL del servizio, l'assenza di trigger e di riavvii automatici e l'esclusività della custodia prima di consentire un singolo avvio della sonda. Il marcatore di dispatch va pubblicato e riletto prima di inviare l'avvio. L'ammissione eventuale di PixInsight resta un'operazione distinta.
