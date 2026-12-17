# BKL-046 MARS/ZTF — risoluzione del piano v9 per tentativo

Il risolutore combina i tre sorgenti vincolati per SHA-256 con un mandato verificato dal chiamante e una lettura R4 riferita alla stessa operazione, prenotazione, sessione e processo padre. Confronta le impronte dei record attivo e originale. Costruisce i campi Orion e M20 con invocazioni distinte, il profilo isolato e due endpoint separati. Al verificatore di custodia consegna gli otto ingressi vincolati e le dieci destinazioni iniziali del componente SPFC, MGC e XSPD.

Il caso nominale produce il piano in memoria. I dieci casi anomali respingono fra l'altro il mandato assente, l'operazione storica, un record originale diverso, il riuso dell'invocazione, la radice estranea e la destinazione già occupata. Due esecuzioni hanno dato gli stessi byte di rapporto.

Il collaudo usa una verifica di firma, una lettura R4 e una custodia simulate. Nel launcher esatto i relativi verificatori devono controllare l'autorità firmata, gli handle originali, la liveness e le altre destinazioni native. Il risolutore non richiede l'ammissione e non avvia PixInsight.
