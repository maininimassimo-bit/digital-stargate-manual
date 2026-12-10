# Runtime BKL-046 con verifica dei verdetti indipendenti

Il pacchetto da 86 file fa risolvere al servizio la politica dei revisori tramite la stessa lettura autenticata dei commenti della PR #659 usata per il trust. Il titolare può attestare entrambe le impronte nello stesso commento, con le righe `DSG BKL046 DECAM V4 TRUST <sha256>` e `DSG BKL046 DECAM V4 REVIEW POLICY <sha256>`. Il firmatario controlla l'impronta della politica e verifica il verdetto, la relazione e il legame con la richiesta prima di mettere a disposizione la chiave di firma del ruolo.

Il collaudo ha ricostruito il pacchetto e caricato il worker da una copia installata in replica NTFS. Ha verificato il rifiuto di commenti privi del legame con il trust, di impronte in conflitto e delle richieste ARB e RQ prive della politica attestata prima del passaggio a Node. I collaudi del registro con firme di prova sono nel dossier della guardia dei verdetti.

La politica delle identità reali non è ancora commissionata. Alla data del collaudo la PR non forniva attestazione del trust o della politica. Restano da qualificare la custodia amministrativa e l'esecuzione con il token reale in Sessione 0. Lo ZIP locale include le prove pubbliche con SID locali. GitHub conserva il manifesto, il codice e il riscontro.
