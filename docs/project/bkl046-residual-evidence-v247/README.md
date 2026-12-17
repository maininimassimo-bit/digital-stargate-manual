# BKL-046 — Verifica del pacchetto IGAPS v6 per le revisioni

Il pacchetto candidato è identificato dal soggetto f5c1f361c236f0af355dae5bf4d401cb35ca4623ba31752b5c407e1cd29a6766. Il controllo rilegge lo ZIP su H: e K:, ogni file vincolato dal manifesto e il coordinatore R4 installato su DSG-Shared.

Due esecuzioni identiche del test offline usano chiavi effimere in memoria e un arresto obbligatorio prima della richiesta di ammissione. Il launcher accetta la catena coerente fino al punto di arresto e respinge tutti gli otto casi alterati o scaduti. Il riscontro è riproducibile e riguarda il contratto di autorizzazione.

Per il collaudo servono le ricevute ARB e RQ Ed25519 del soggetto esatto emesse da autorità distinte. RQ deve vincolare l'hash ARB. La distribuzione deve vincolare entrambe le revisioni, DSG-Shared, il manifesto R4 e il kit. Servono poi una registrazione firmata valida e il supervisore autorizzato nel momento della richiesta. Le ricevute effettive vanno conservate e verificate tramite il canale di fiducia stabilito. Nessuna ammissione richiesta e zero chiusure scientifiche.
