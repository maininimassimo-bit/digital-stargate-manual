# BKL-046 DECam v4 — lettore della custodia permanente dell'operatore

Il lettore verifica l'identita' pubblica commissionata e ne confronta
chiave, ruolo e SID con la catena che l'ingresso SCM deve avere verificato.
Ricontrolla il record DPAPI protetto prima della firma, rifiuta la
sostituzione del blob e consegna al firmatario unicamente il materiale
dell'operatore previsto per quell'iscrizione.

Su DSG-Shared e' stata verificata la prova pubblica della chiave
permanente gia' commissionata. L'apertura della custodia permanente
e' stata respinta con il token ordinario. La prova di firma ha usato
una chiave effimera protetta e riaperta con DPAPI CurrentUser. Il test
ha respinto anche ruolo diverso, iscrizione estranea, blob alterato
o sostituito e prova pubblica alterata.

Il servizio permanente DSGDecamV4Operator risulta fermo, manuale e
con SID ristretto. Mantiene l'ingresso di commissionamento. L'innesto
operativo richiede un ingresso SCM revisionato che verifichi il token
e rilevi l'attestazione reale del trust. Il lettore rifiuta lo stato
PENDING_OWNER_ATTESTATION. Nessun mandato di produzione e nessun
avvio PixInsight.
