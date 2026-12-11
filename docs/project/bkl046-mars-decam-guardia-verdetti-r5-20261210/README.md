# Verifica dei verdetti nel registro di emissione BKL-046

L'adattatore lega il verdetto firmato alla richiesta esatta, al fascicolo, ai tre soggetti misurati e alla relazione di revisione. RQ vincola anche le tre ricevute ARB contenute nella sua richiesta. Il registro ricontrolla il verdetto nel passaggio che consuma l'autorizzazione e prima di consentire la firma. La stessa autorizzazione non può consumare di nuovo un corpo già registrato.

Il test usa chiavi Ed25519 di prova e record di consumo reali su NTFS. Copre prove assenti, relazioni alterate, sostituzione delle ricevute ARB, scadenze, riuso e modifica del verdetto dopo il consumo. L'adattatore richiede al chiamante un'impronta autenticata delle identità dei revisori. La provenienza di quell'impronta e l'uso dell'adattatore dal servizio in Sessione 0 restano da qualificare.
