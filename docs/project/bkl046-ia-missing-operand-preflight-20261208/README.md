# BKL-046 · Intercettazione degli operandi mancanti prima dell'inferenza

Il controllo riceve esclusivamente i due operandi già risolti. Se uno manca, restituisce UNKNOWN prima di inviare la richiesta al modello. Distingue zero e falso da un valore mancante e rifiuta i tipi estranei al contratto. Le richieste complete mantengono gli stessi prompt, seed, modello e impostazioni del test precedente.

Su 72 richieste, 24 si fermano al controllo e 48 arrivano al modello locale. Le 48 etichette delle richieste complete coincidono tutte con il riferimento, inclusi sette errori espliciti in forma JSON e tre in forma di frase. Fra le 24 richieste incomplete si eliminano otto YES e dieci NO. Le sei astensioni già corrette rimangono UNKNOWN. Le risposte corrette complessive passano da 17 a 25 su 36 per la forma JSON e da 18 a 28 su 36 per la frase.

La regola vale per l'assenza esplicita di un operando risolto. La correttezza, pertinenza e provenienza degli operandi presenti restano requisiti distinti. I casi completi conservano gli errori del modello. Il test usa un campione già esaminato e non apporta unità confermative indipendenti. Nessuna chiamata a pagamento o esecuzione PixInsight.

Riprodurre con misura.py, passando runtime locale congelato, verifica.py del confronto v324/v325, directory del test delle forme della relazione e una nuova directory di uscita. Le due repliche producono entrambi i JSON identici e chiudono il server temporaneo. [Test di riferimento](https://github.com/maininimassimo-bit/digital-stargate-manual/commit/44e95fc95da61323d34aaecee3d1f4563eb680d3)
