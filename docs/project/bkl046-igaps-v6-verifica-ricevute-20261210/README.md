# BKL-046 | Verifica preventiva delle ricevute IGAPS v6

Il controllo riutilizza il modulo di autorizzazione del launcher
IGAPS v6 alla sua impronta verificata. Riceve cinque documenti
JSON e l'impronta di fiducia verificata tramite un canale
autenticato indipendente dal fascicolo. Le directory di lavoro e
del kit vanno prese dal piano autorizzato per DSG-Shared.

```powershell
& $node $verifica $cartellaRicevute $improntaAttestata $cartellaLavoro $cartellaKit
```

Il fascicolo contiene `trust.json`, `arb.json`, `rq.json`,
`deployment.json` ed `enrollment.json`. Le firme e i vincoli
fra le ricevute sono verificati sui byte ricevuti. Il supervisore
è rappresentato dalla sola chiave pubblica attestata. Il controllo
si ferma prima di consumare l'iscrizione o richiedere ammissione.
La disponibilità operativa della chiave privata del supervisore
resta una verifica separata della prova nativa.

Il collaudo ha usato chiavi effimere. La catena valida ha passato
la verifica e cinque varianti sono state respinte. Fra queste
la sostituzione integrale del fascicolo con una catena
coerente sotto un'altra radice di fiducia. Il collaudo è stato
ripetuto con lo stesso esito. Le ricevute operative restano da
acquisire tramite le autorità incaricate.
