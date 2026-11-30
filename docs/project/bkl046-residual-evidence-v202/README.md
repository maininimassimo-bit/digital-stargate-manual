# BKL-046 · Endpoint Drizzle su standard input e output

L'endpoint Node pubblica l'annuncio nel percorso dell'avvio, accetta la consegna sul primo frame e verifica l'autorità R4 durante apertura, scrittura e rilettura. Esige il percorso esatto e la sequenza bootstrap, open, put, read, EOF. Un errore produce una diagnosi su stderr e un'uscita a 37.

Due serie con pipe Windows reali, processi testimone e registro R4 isolato hanno prodotto lo stesso rapporto. La modifica del record R4 prima del put ha lasciato il deposito vuoto. Con attestazione alterata la cattura e la chiusura sono state respinte. Nel caso valido la finestra è stata chiusa e R4 ha rilasciato dopo l'uscita del padre.

I test hanno usato un relay Python e una ricevuta sintetica. Restano l'integrazione con il client PJSR candidato, il congelamento della configurazione definitiva, la revisione indipendente e l'ammissione. PixInsight non è stato avviato.
