# BKL-046 · Sensibilità del fit delle righe alla covarianza MUSE

Lo script riproduce esattamente i fit precedenti, poi li ripete con due scenari per apertura. Ogni scenario usa l’RMS e la correlazione a un canale rilevati in una delle due finestre laterali. La matrice assume che la correlazione decada geometricamente con la separazione spettrale. Mantiene maschere, regressione locale, limiti del fit e soglia SNR.

Le cinque aperture con Hα e [N II] 6583 misurate restano valide in entrambi gli scenari. Hα rimane fuori dai criteri nel sesto caso. Nei dieci confronti validi il rapporto [N II]/Hα aumenta dello 0,47–3,71% rispetto al fit originale. Le incertezze condizionate del flusso crescono di 1,51–3,58 volte per Hα e di 1,48–3,56 volte per [N II] 6583. La dispersione delle finestre laterali può includere residui sistematici. Gli scenari non stimano la covarianza congiunta tra le righe e non qualificano l’incertezza del rapporto o la fotometria tra strumenti.

Per riprodurre usare verifica.py con il percorso delle dipendenze Python, la cartella del cubo ESO, la cartella delle esposizioni HST, il rapporto di rumore empirico e un nuovo output. Lo script verifica le impronte del codice, del rapporto delle righe e del rapporto del rumore. [Fit precedente](../30dor-muse-cubo-eso-20261203/README.md) · [Rumore empirico](../30dor-muse-rumore-empirico-20261203/README.md)
