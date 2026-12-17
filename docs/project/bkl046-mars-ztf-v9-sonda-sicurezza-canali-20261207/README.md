# BKL-046 MARS ZTF v9 — ACL dei canali verso il servizio

I descrittori dei named pipe distinguono il SID di logon interattivo e il SID
del servizio. Il client ottiene i diritti individuali di comunicazione. La
qualifica ha usato il kernel di DSG-Shared e token temporanei con SID
restrittivi. Il SID atteso ha scambiato messaggi, un SID diverso è stato
respinto e la creazione di un'ulteriore istanza da parte del client ha
restituito accesso negato.

I token di prova sono eseguiti nella sessione interattiva. Restano da verificare
il servizio con SID ristretto in Sessione 0 e l'accesso reciproco agli handle dei
processi tra sessioni. Nessun servizio è stato avviato.
