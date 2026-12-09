# BKL-046 — catena storica verificata da GitHub, v389–v352

Sono state riletti 76 documenti, due per versione. Il controllo verifica i byte, dimensione, SHA-256 e identificatore del blob Git. Per 37 passaggi verifica il collegamento al genitore per entrambi i documenti. Le prime 24 coppie coincidono in due traversate che usano gli stessi pin iniziali.

La catena recente usa manifesti di provenienza con impronta congelata. Le versioni meno recenti trovano i genitori nei riferimenti incorporati nel file di conoscenza e, quando disponibile, nel commit di base dell'intervallo. In v352 i due hash dei genitori sono presenti, mentre il verificatore non ha ricavato un riferimento Git comune per localizzarli. Serve quindi una verifica separata della storia di quei percorsi.

La prova riguarda la catena dei due documenti. Rimangono aperti la verifica di tutte le dipendenze storiche, gli archivi originali residui e la baseline finale. Per riprodurre usare verifica-estesa.py con GitHub CLI, una destinazione nuova e il limite inferiore 330.