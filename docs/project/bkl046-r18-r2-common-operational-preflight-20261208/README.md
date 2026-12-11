# BKL-046 · Preflight delle firme operative del coordinatore comune R18 R2

Su DSG-Shared, sei file canonici installati coincidono con la baseline dichiarata. Coincidono anche tre file candidati, il manifesto proposto, il CURRENT proposto e i due verbali tecnici delegati. L'ingresso protetto candidato restituisce R4_COMMON_REVIEW_TRUST_ANCHOR_REQUIRED. Il registro state resta fuori dal preflight.

La bozza ARB è pronta nei byte esatti che il verificatore usa per Ed25519. SHA-256 8f0519b390a77a0d3e5c8a4c71644836aea0700d2a3f119050b62be6bce875c9. È una richiesta da firmare riferita al soggetto accfec588da141221ce1ada16b37a9ab59131624e4b42f8dc73cedaa0b461478. La richiesta RQ di produzione dovrà incorporare l'impronta della ricevuta ARB firmata effettiva.

Il banco firma la bozza esatta con una chiave effimera e compone sette file in memoria. Rifiuta la stessa bozza priva di firma, la firma ARB ottenuta dalla chiave RQ e una ricevuta RQ legata all'impronta sbagliata. Nessuna chiave o firma di prova è pubblicata. L'esecuzione di collauda.cjs ha riprodotto il medesimo rapporto con nuove chiavi effimere.

L'inventario Windows ha rilevato DSGMarsV12Arb, DSGMarsV12Rq e DSGMarsV12Mandate in stato Stopped e con avvio Manual. Ciascuno usa la propria identità di servizio e punta al worker verificato che iscrive le chiavi. Il fascicolo non attesta un'abilitazione a emettere le firme operative del coordinatore comune. Per l'attivazione servono un'autorità attestata per DSG_PI_COMMON_COORDINATOR_R18_R2 e un percorso d'emissione qualificato. Il mandato MARS v12 e i verbali tecnici comuni hanno soggetti distinti. Nessun servizio avviato, nessuna ammissione e nessun avvio PixInsight.

Riproduzione su DSG-Shared con il Node del firmatario. Eseguire preflight.cjs per il rapporto, preflight.cjs arb-body per i byte senza newline e collauda.cjs per i quattro controlli di composizione. Il fascicolo è in sola lettura rispetto ai file canonici.