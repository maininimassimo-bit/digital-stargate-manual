# Ripetibilità stellare tra epoche ZTF distinte

Lo stesso elenco Gaia già vincolato guida la ricerca dei centroidi sulle sei immagini. Il confronto usa le aperture da 3 e 7 pixel e la regola di supporto DQ della fotometria appaiata. I ritagli sono centrati sul picco di ciascuna epoca e condividono la geometria relativa del riquadro, senza ricampionare i pixel sullo stesso cielo. Le pose non sono state omogeneizzate in PSF.

Due gruppi a scacchiera di settori del rivelatore si alternano in stima e verifica. Il primo gruppo stima lo spostamento mediano e il rapporto fotometrico mediano per predire il secondo, poi i ruoli si invertono. Ogni riga riporta l'intervallo osservato sui sei gruppi di verifica (tre pose per due gruppi).

| Campo | Stelle per epoca | P95 residuo di registrazione (px) | P90 flusso a raggio 3 | P90 flusso a raggio 7 |
|---|---:|---:|---:|---:|
| Orion | 131–137 | 0,563–0,632 | 1,44–4,22% | 1,05–1,76% |
| M20 | 16–18 | 0,486–0,568 | 2,11–6,22% | 2,59–3,89% |

Con la sola correzione di zero punto dagli header, il P90 a raggio 7 è 1,52–2,42% in Orion e 4,31–7,83% in M20. M20 usa un ritaglio più piccolo; l'immagine originale è marcata dal bit 26 nell'archivio. I gruppi spaziali tengono fuori gli oggetti usati per adattare scala o spostamento, ma le stesse sorgenti possono contribuire a più notti. Gli intervalli descrivono questo campione. Una coppia nativa derivata dagli stessi pixel post-SPFC ha un dominio d'errore diverso; questi risultati non fissano una soglia di accettazione MGC.

Due esecuzioni hanno prodotto SHA-256 ecf46fc604f097d31f9ba460a436e4af03e2543dc63173c417ce28089f5ca054.

    python -B misura-ripetibilita.py RADICE_ARCHIVIO DIRECTORY_EPOCHE nuovo-riscontro.json
