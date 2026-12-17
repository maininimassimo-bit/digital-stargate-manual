# BKL-046 · Riscontro delle attestazioni documentali PJSR v600

Le 239 righe modificate nella proiezione v600 riguardano oggetti PJSR. Per ognuno la matrice registra due criteri documentali soddisfatti in staging e in attesa di attestazione formale. I criteri riguardano la definizione completa dell’oggetto e il raccordo dei suoi membri con il livello di evidenza e il dominio dichiarati.

Sono stati verificati gli SHA-256 dei 643 file distinti richiamati da 1.535 riferimenti, per 148.883.725 byte. La seconda esecuzione ha usato l’altra copia della matrice e ha riletto gli stessi file di evidenza. Le ricevute coincidono. Due oggetti hanno una voce dedicata alle verifiche native circoscritte dei componenti che li usano. Tutte le 239 attestazioni riportano ammissione scientifica falsa e l’attestazione formale resta pendente.

Eseguire `verifica.py` con la radice dello studio, la matrice JSON v600 e il `riscontro.json` del ricalcolo integrale pubblicato nel commit `565c4e648295e15c4a418b9336713508927bec2c`. La verifica rilegge gli allegati dagli archivi locali.