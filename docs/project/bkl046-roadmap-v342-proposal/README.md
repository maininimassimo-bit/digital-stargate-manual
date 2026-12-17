# BKL-046 · Riscontro e proposta per la Roadmap pubblica

Il JSON pubblico ha risposto HTTP 200. I byte coincidono con la proiezione in main al commit 977816df5d512005f4ab49596e0b3558684139f7. Il sorgente governato e la proiezione hanno gli stessi blob su main e sulla PR #627 prima di questo dossier. La data esposta è ancora 2026-10-13 e le voci BKL-046 e BKL-051 sono entrambe attive. Il rendiconto v342 è disponibile nel ramo della PR. [Roadmap pubblica](https://maininimassimo-bit.github.io/digital-stargate-manual/roadmap/) · [Dati pubblici](https://maininimassimo-bit.github.io/digital-stargate-manual/data/roadmap.json) · [Rendiconto v342](../bkl046-rendiconto-v342/README.md)

La proposta aggiorna solo il testo della voce BKL-046, il testo del traguardo della riapertura e la data della proiezione. Sono conservati lo stato delle due milestone, il traguardo storico BKL-046, currentPackage, nextMilestone e target. Il generatore canonico verifica l'allineamento sia prima sia dopo la modifica in replica. Il controllo include le evidenze annidate dei manifest AP-013 e AP-014. La proposta non è stata applicata a main o pubblicata sul sito.

Riproduzione su una copia scrivibile dei file del generatore ai percorsi fissati dal manifesto delle fonti, con Node e Python:

    python -I -S -B proietta.py percorso-copia proposta.json riscontro-ripetizione.json

Il banco scrive solo il sorgente e la proiezione nella copia ricevuta. La copia deve iniziare dal sorgente originale e dalla proiezione pubblica verificata.
