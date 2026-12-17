# BKL-046 · Verifica del deployment G191B2B

Il verificatore richiede un descrittore ancorato dal canale di deployment. Vincola soggetto, archivio di revisione, manifest della fixture, launcher, runtime, coordinatore, host, boot e sessione. Le firme ARB e RQ devono usare chiavi distinte. Entrambe devono approvare gli stessi byte e RQ deve vincolare la propria ricevuta all'impronta di ARB. Solo dopo i controlli il verificatore restituisce la chiave pubblica del supervisore autorizzato.

Due esecuzioni con chiavi effimere hanno accettato il caso valido e respinto undici casi, tra cui fixture o archivio diversi, chiavi riusate, firma fuori ruolo, ricevuta RQ scollegata, descrittore scaduto e boot diverso. Nessuna produzione, ammissione o esecuzione PixInsight è attestata. Il servizio installato per MARS ha uno scope distinto dal firmatario G191B2B.

Per riprodurre, passare a genera.py il verificatore CAL-9560 e un nuovo output. Eseguire collauda.cjs con il file deployment.cjs generato. [Pacchetto di revisione](../g191b2b-revisione-20261203/README.md)
