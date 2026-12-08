# Handover — autofocus NINA e plate solver, 8 dicembre 2026

| Campo | Valore |
|---|---|
| Versione | 1.1 |
| Stato | Analisi offline e configurazione salvata; collaudo fisico aperto |
| Branch aggiornamento assestamento | docs/nina-af-settle-20261208 |
| Rilascio precedente | PR #668, autofocus e ASTAP/D80 |

L’Owner richiede calibrazione dallo storico C8/Quattro, attenzione alla velocità, esposizioni per filtro e facoltà di impostare gain/offset AF, senza attivare strumentazione, con documentazione GitHub comprensiva del plate solver.

[Dossier operativo completo](../operations/nina-autofocus-platesolver-2026-12-08.md).

- Analizzati 103 report C8 e 60 TEST Quattro; nessun report Copy. Confronto tre modelli su 98+58 curve con almeno sette punti validi.
- Iperbole pesata asimmetrica conservata C8; simmetrica scelta Copy. Passo 200/5000, offset iniziale 4/3, un frame/punto e guardie esistenti conservati.
- Aggiornamento successivo autorizzato: assestamento C8 3→2 s, Copy 3→1 s; nuovo backup privato su J: `backup-before-settle.zip` CRC PASS, rilettura dei 17 file PASS (due conformi ai preparati, altri 15 byte-identici). Nessun caricamento/runtime o comando hardware; collaudo sul cielo ancora da effettuare. Rollback della sola riduzione dal distinto backup pre-assestamento.
- Tempi AF espliciti: C8 6 s L-Pro/L, 10 s RGB, 15 s Hα/SII/OIII; Copy 5 s LPRO/UHC, 10 s Extreme.
- Gain/offset AF 15/132 e 910/99: gli stessi valori camera precedenti, resi espliciti; nessuna variazione delle LIGHT.
- Offset fra filtri C8 disabilitati perché nulli/non calibrati. Nessun backlash o compensazione termica inventati.
- Backup e readback completi dei 17 file; modificati solo due profili inattivi, TEST attivo preservato.
- Precedente ASTAP/D80 conservato sui tre profili; downsample 1 solo C8, 2 Copy/TEST; due tentativi, intervallo 1 minuto.
- Nessuna acquisizione, movimento, connessione o disconnessione. Nessuna modifica alle sequenze o ripresa delle elaborazioni; H/K esclusi.
- Residui: misure sul cielo, saturazione/numero stelle, tempi narrowband, backlash/verso C8, offset filtri e recovery delle sequenze.

I manifest individuali e i profili integrali sono privati e contengono dati da non pubblicare. Non confondere diagnosi storica, file salvati, caricamento runtime e collaudo fisico. Il prossimo normale caricamento di C8/Copy leggerà le impostazioni salvate; non è stato forzato durante la sessione TEST.

CI exact-head, ARB→Release Quality, merge e Pages vanno letti nelle ricevute reali della PR: questo documento non li anticipa. Nessuna milestone scientifica o authority promossa.
