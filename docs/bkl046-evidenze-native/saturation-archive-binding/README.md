# BKL-046 — Vincolo dello ZIP numerico nella ricevuta CAL-9560

Candidata offline da v785. Il firmatario e il verificatore controllano i tre membri dello ZIP canonico, i loro digest e il legame con la stessa richiesta, prenotazione e identità del processo. Il formato ammesso è quello scritto da freeze_outputs.py su DSG-Shared.

Per riprodurre il test, passare a test.cjs i tre percorsi dello ZIP numerico di v785, di exit_receipt.cjs e di test-body.cjs. Il caso positivo usa lo ZIP reale di replica con chiave e osservazione grafica sintetiche. Il test copre anche prenotazione diversa, modifica di un membro e dati accodati. Questa candidata resta da integrare nel launcher e da revisionare prima di un rilascio.