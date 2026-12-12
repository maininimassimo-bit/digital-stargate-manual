# BKL-046 — Verifica indipendente della ricevuta CAL-9560 in replica

La seconda esecuzione conserva la busta firmata, la chiave pubblica effimera e i byte esatti del contesto. Un processo Node separato ha verificato firma, ZIP, cattura, console, identità Windows e ricevuta di rilascio del custode. La chiave privata era effimera e non fa parte delle evidenze.

I file binari e il contesto completo sono conservati nell’archivio fisico H:. Per la verifica, concatenare exit_receipt.cjs da saturation-release-readback-replica e audit-tail.cjs, poi eseguire il file con Node 24, passando la directory degli artefatti. Per ripetere la prova grafica, seguire il dossier della prima replica e usare replay.py e consumer-tail.cjs di questa versione.

Test con un testimone WinForms, custode R4 in un registro temporaneo, metriche v785 e firmatario effimero. Restano da qualificare la prova PixInsight, il firmatario di produzione e l’ammissione canonica.
