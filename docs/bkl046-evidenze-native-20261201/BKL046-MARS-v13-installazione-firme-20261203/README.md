# BKL-046 · Verifica delle firme nell'installatore MARS v13

La candidata verifica le quattro firme sui dieci file già caricati in memoria. Gli stessi byte sono usati per l'eventuale installazione. Il runtime Node e i due moduli sono fissati per SHA-256. Node riceve direttamente i byte dei moduli verificati. L'impronta di fiducia deve arrivare dal canale autenticato.

Su DSG-Shared, per entrambe le sequenze il controllo ha accettato quattro firme di prova e ha respinto una firma operatore emessa con la chiave ARB anche dopo aver ricalcolato l'indice. L'installazione da ogni directory di prova è stata respinta all'ingresso. Restano da qualificare l'installazione protetta con firme di produzione e l'ammissione R4.

Per riprodurre, usare genera-fixture.cjs con il percorso dello staging BKL046-MARS-roundtrip-qualifica-runtime-v10. I record JSON riportano i parametri pubblici per InspectFixture.