# BKL-046 · Variazione della misura in apertura dopo Drizzle su N11B

Il confronto usa otto esposizioni ACS/WFC FLC di N11B in F658N e F660N, ciascuna ricostruita separatamente con Drizzle 2.2.0 e kernel Square. Il centro Gaia, la maschera DQ e il fondo planare stimato sul rivelatore tra 0,45″ e 0,65″ sono comuni alla misura d'ingresso e a quella ricostruita. I valori sono ratei integrati con pesi di area, riportati a un'area nominale di 0,05″ × 0,05″. Per l'ingresso l'area si stima dal Jacobiano locale del WCS. Per la ricostruzione si usa l'area del pixel di uscita. Le aperture hanno lo stesso centro e raggio nel cielo e sono integrate con suddivisione 24 × 24 e 48 × 48.

| Raggio | Banda | Confronti validi | Variazione dopo Drizzle | Valore assoluto oltre 1% |
|---|---|---:|---:|---:|
| 0,10″ | F658N | 32/32 | −5,01% … +1,16% | 19 |
| 0,10″ | F660N | 32/32 | −5,20% … +1,60% | 23 |
| 0,25″ | F658N | 32/32 | −1,46% … +1,37% | 8 |
| 0,25″ | F660N | 32/32 | −2,49% … +2,20% | 6 |
| 0,35″ | F658N | 8/32 | −1,25% … +1,05% | 2 |
| 0,35″ | F660N | 16/32 | −2,56% … +2,11% | 6 |

Cinque esposizioni hanno almeno un pixel DQ escluso nell'apertura da 0,35″. Le corrispondenti 40 misure sono escluse. Nei 152 confronti validi il passaggio da 24 × 24 a 48 × 48 cambia la variazione di al massimo 0,12 punti percentuali, arrotondati. La soglia dell'1% è descrittiva.

Il motore mantiene il rateo uniforme di controllo in ogni pixel ricostruito valido e l'area numerica è verificata rispetto a πr² con tolleranza 0,20%. La misura riguarda una sola sorgente e usa l'area derivata dal WCS come approssimazione. Servono ancora una verifica con mappe PAM ACS ufficiali su un campo indipendente, una propagazione d'incertezza riferita allo stesso confronto in apertura e la prova nativa PixInsight con ammissione R4. Nessuna chiusura scientifica viene dichiarata.

Per riprodurre, eseguire verifica.py con gli argomenti directory di uscita, runtime Astropy/NumPy, runtime Drizzle e radice dell'archivio. Il codice controlla le impronte delle esposizioni e del motore. Il riscontro è riprodotto byte per byte in due esecuzioni.

[Fotometria ACS](https://hst-docs.stsci.edu/acsdhb/chapter-5-acs-data-analysis/5-1-photometry) · [Documentazione del motore Drizzle](https://spacetelescope-drizzle.readthedocs.io/en/latest/api/drizzle.resample.Drizzle.html)
