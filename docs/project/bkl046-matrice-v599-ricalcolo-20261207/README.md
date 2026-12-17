# BKL-046 · Ricalcolo delle impronte dalle righe integrali

Il ricalcolo sulle righe JSON integrali della matrice v599 riproduce tutte le 4.920 impronte dell’indice GitHub. Due directory di archivio su H: hanno fornito copie distinte dei quattro file di matrice e il confronto ha prodotto ricevute identiche. Il confronto v562–v599 individua 77 righe modificate. Tra v598 e v599 cambia una sola riga, `process:MLDenoise`. Le 4.920 impronte ricalcolate dalla v600 coincidono con il rendiconto v600 e le 239 differenze rispetto alla v599 coincidono esattamente con le attestazioni documentali registrate.

La ricevuta conserva identificatori e impronte delle righe cambiate. Il ricalcolo verifica la provenienza delle impronte e lascia aperta la validazione scientifica.

Eseguire `verifica.py` con la directory contenente le matrici v562, v598, v599 e v600, il TSV GitHub al commit `c30db964d755d69e42f7a6af19bdd7b7922af30f` e il rendiconto CSV v600. Lo script verifica tutti gli SHA-256 prima del confronto.