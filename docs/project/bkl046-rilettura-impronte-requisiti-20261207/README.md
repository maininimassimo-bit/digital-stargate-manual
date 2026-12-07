# BKL-046 · Riscontro delle impronte dei requisiti

Le due copie del contenitore storico v571 hanno prodotto lo stesso riscontro. Il testo dei criteri è stato riletto dal registro v22 incorporato nella conoscenza v1.146. Le 4.920 identità, i conteggi per requisito e le impronte ricalcolate dei 14.521 criteri coincidono con l’indice GitHub al commit `c30db964d755d69e42f7a6af19bdd7b7922af30f`.

Per 4.843 requisiti coincide anche l’impronta di riga registrata nel v22. Per gli altri 77 il rapporto conserva le due impronte e l’esito della ricerca nella cronologia incorporata. Nessuna delle 77 impronte pubblicate compare come impronta precedente nella cronologia della stessa riga. Per attribuire queste differenze servono i contenuti delle righe congelate che produssero gli SHA-256 pubblicati. Il riscontro riguarda la tracciabilità e lascia aperta la validazione scientifica.

Per riprodurre il risultato, eseguire `verifica-impronte.py` passando il contenitore v571 ricostruito e il TSV GitHub del commit indicato. Lo script verifica le impronte dei due ingressi prima della lettura.