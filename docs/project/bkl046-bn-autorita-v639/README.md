# BKL-046 — Verifica delle revisioni e della disponibilità del peer

Il modulo verifica l'impronta dell'ancoraggio e quattro chiavi pubbliche Ed25519 distinte per ARB, RQ, operatore e peer grafico. Le revisioni devono approvare gli stessi SHA-256 del piano, della matrice e del launcher. RQ deve riferire l'impronta della ricevuta ARB. La richiesta dell'operatore deve riferire entrambe le ricevute e avere validità per la stessa sessione e lo stesso avvio di Windows.

Il launcher invia al peer un nonce casuale e la richiesta è consumata in memoria prima dell'invio. La risposta firmata deve legarsi all'intera sfida, alla richiesta e alla sessione e arrivare entro 15 secondi o entro la scadenza della richiesta, se precedente. Il launcher v638 prevede un record di consumo persistente prima di chiedere R4. Il peer dovrà essere collegato al kernel interattivo effettivo con un trasporto qualificato.

Diciannove scenari offline hanno verificato il caso valido e il rifiuto di ruoli duplicati, revisioni incongruenti, richiesta scaduta, credenziale errata, risposta fuori contesto e peer irraggiungibile. Anche la ripetizione della richiesta valida è stata rifiutata. Il banco ha generato chiavi effimere. Nessuna chiave o decisione di produzione è stata creata e nessuna prova PixInsight è stata avviata.

[Verificatore](autorita.cjs) · [Collaudo](collauda.cjs) · [Riscontro](riscontro.json)
