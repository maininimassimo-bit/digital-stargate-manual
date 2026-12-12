# BKL-051 F06 · Riferimento ottico per gli estremi di posa

Il banco dimostrativo usa impulsi luminosi misurati da un fotodiodo su un contatore comune. Ogni impulso è associato a una regione distinta e calibrata della stessa immagine. Dall'intervallo di fotometria, corretto per il fondo, e dall'intervallo di risposta per tick si ricava un limite inferiore e superiore al tempo di sovrapposizione con la posa. Il modello richiede una singola integrazione contigua e una risposta calibrata e non satura. La risposta di una camera reale resta da misurare.

Il verificatore conserva l'incertezza degli estremi di ciascun impulso. L'intervallo esterno dell'impulso impone un limite inferiore di sovrapposizione e quello interno impone un limite superiore. Per ogni regione in cui le espressioni sono affini, un'intersezione esatta in aritmetica razionale conserva tutte le coppie di inizio e fine ammissibili. Il risultato arrotonda gli estremi verso l'esterno. Il controllo rifiuta una posa quando i vincoli sono incompatibili oppure lasciano estremi troppo ampi.

Nei tre casi sintetici le larghezze dei due estremi vanno da 7 a 10 tick, equivalenti a 7–10 µs sul contatore di prova da 1 MHz. Un controllo indipendente ha enumerato tutte le coppie a tick interi nelle finestre grossolane. Ha trovato rispettivamente 49, 42 e 54 coppie compatibili, tutte comprese nei limiti del verificatore. Otto casi negativi coprono saturazione, assegnazione ripetuta di una regione, contatore difforme, impronta del piano, segnale fisicamente impossibile, posa ambigua, assenza di segnale e calibrazione senza un limite inferiore di risposta.

Le origini dei file sono dichiarate con impronte di fotogramma, fotodiodo, calibrazione e fotometria. Il lettore risolve i limiti a partire da quei dati e non autentica la strumentazione o le attestazioni. I valori del banco non sono prestazioni misurate della QHY695A. Per confrontare con il trigger-out occorrono un riferimento ottico qualificato sulla camera e le due coppie di fronti sullo stesso contatore attestato.

Le due repliche definitive coincidono con SHA-256 89e315253f6abab65c08ccf5b020e1e80780d7cd496829e8d6e866aa48fab041. Nessuna acquisizione fisica, prova PixInsight o richiesta R4.

[Qualifica del trigger-out](../bkl051-f06-qhy695a-qualifica-trigger-out-20261204/README.md)
