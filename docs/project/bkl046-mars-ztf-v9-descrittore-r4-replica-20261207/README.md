# BKL-046 MARS/ZTF — descrittore v9 nella replica R4

Il test usa il guardiano installato su un registro isolato, i record del padre originale della replica e otto ingressi con custodia NTFS. Il descrittore candidato v9 accompagna la pipe, il terminale e il permesso di chiusura. Il permesso deve puntare all'ingresso PJSR previsto dal descrittore.

Il banco dell'autorità usa chiavi Ed25519 effimere. Include un permesso correttamente firmato per un ingresso PJSR diverso e verifica che sia respinto. La replica esegue un testimone con stadi scientifici simulati. Verifica gli artefatti simulati, la rilettura terminale, il rifiuto del permesso riferito al descrittore precedente e la conservazione degli handle degli ingressi fino all'uscita osservata. L'esito del rilascio riguarda il registro isolato.

Il file riscontro.json riporta il collaudo con il vincolo PJSR. Il banco separato in autorita-test contiene il riscontro dei controlli sulla firma e sull'ordine delle azioni. Il registro canonico è osservato in sola lettura. Restano aperti il collaudo SCM, la qualifica del launcher operativo, le revisioni ARB e RQ del launcher e l'ammissione R4 per la prova nativa.
