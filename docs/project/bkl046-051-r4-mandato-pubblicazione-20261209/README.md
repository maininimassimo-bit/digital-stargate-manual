# R4 · Verifica del mandato per la pubblicazione protetta

Il candidato lega il mandato Ed25519 alla sequenza completa delle 23 fasi, alle impronte dell'installatore e delle due ricevute ARB/RQ, alla VM DSG-Shared e alle identità del registro, del lock e dell'archivio. L'impronta della chiave pubblica dell'Owner viene fornita a parte e deve provenire da una fonte autenticata. Il verificatore ricontrolla la scadenza, lo stato della custodia e la fase richiesta a ogni invocazione. Il mandato copre la pubblicazione mentre il lock è protetto. L'azione di riapertura è rifiutata.

Il collaudo ha usato il catalogo con le ricevute effimere già verificate e una chiave Owner generata in memoria. Ha accettato tutte le fasi previste e respinto 17 condizioni, fra cui la firma estranea, l'installatore diverso, l'alterazione o il riordino delle fasi, la prenotazione presente e la scadenza durante la sequenza.

Per il passaggio in produzione servono il mandato autentico e il collegamento al processo che tiene l'handle Windows e verifica l'identità dell'archivio. Il collaudo non ha emesso mandati di produzione, scritto nel coordinatore canonico o chiesto un'ammissione.
