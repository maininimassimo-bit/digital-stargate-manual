# Pegasus: proiezione ambientale interna

Filtro read-only usato dal collettore Allsky. La proiezione è autorizzata per **temperatura ambiente e umidità dell’interno cupola**, non per controlli o altri dati della Powerbox.

Installare `pegasus_indoor.py` accanto a `dsg-live-telemetry.py`; importare `project` e assegnare `result['indoor'] = project()` prima della scrittura atomica del JSON esistente. Il servizio deve avere accesso in sola lettura al database locale; non estendere i permessi al server web o alla rete.

`python -m unittest discover -s tools/allsky/indoor -p 'test_*.py'`

Il database è aperto con `mode=ro`, connessione chiusa esplicitamente; nessun accesso seriale. Allowlist: `source`, `location`, `state`, `measured_at`, `fresh_until`, `temperature_c`, `humidity_pct`. CORS del solo endpoint HTTPS pubblico è limitato a `https://maininimassimo-bit.github.io`, senza credenziali. Non copiare database, audit, seriali o configurazione TLS nel repository.

[Procedura completa](../../../docs/operations/allsky-pegasus-powerbox.md#dati-ambientali-interni-nel-portale-7-dicembre-2026).
