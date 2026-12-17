# BKL-046 MARS DECam · identità permanenti V4

Su DSG-Shared sono state generate identità Ed25519 distinte per ARB, RQ, deployment, operatore e osservatore. I primi quattro ruoli hanno ciascuno un servizio Windows di commissionamento con account virtuale e SID ristretto. I servizi sono fermi con avvio manuale. L'osservatore è stato commissionato nella sessione interattiva di DSGSetup.

Il controllo ha verificato la riapertura delle chiavi tramite DPAPI CurrentUser e le cinque prove di possesso. Dal token ordinario dell'osservatore sono state respinte le aperture in lettura delle quattro custodie dei servizi. Il fascicolo contiene le chiavi pubbliche, le loro impronte e il trust candidato.

Le due attestazioni precedenti sulla PR #659 riguardano il recupero MARS v334 e MARS v12. Per questo trust DECam V4 l'impronta da attestare sulla PR #659 è quella del file `trust-candidato.json`. La riga qui sotto identifica esattamente il fascicolo pubblico.

```text
DSG BKL046 DECAM V4 TRUST fb77a6a007f3f49f12832c0d36aec1c01fc5c2e852b8373f0cddb59a4b313906
```

Il commissionamento non emette mandati e non vale come attestazione. Restano le revisioni reali, il collegamento del firmatario operativo e l'ammissione R4. Nessuna modifica al registro canonico e nessun avvio di PixInsight.
