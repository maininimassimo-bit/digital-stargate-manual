# BKL-046 — Ripetibilità fotometrica interna DECam

31 sorgenti Gaia DR3 selezionate in due campi, con tre visite per campo. Per ogni sorgente e coppia di visite, la differenza di magnitudine strumentale è corretta sottraendo la mediana delle altre sorgenti dello stesso campo. Il protocollo è stato fissato prima del calcolo.

- L'apertura di raggio 5 pixel con il fondo di riferimento dà mediane del residuo assoluto da 0,007 a 0,016 mag e 90° percentili da 0,018 a 0,034 mag.
- L'apertura da 3 pixel dà mediane da 0,009 a 0,025 mag e 90° percentili da 0,028 a 0,063 mag.
- Per 5 pixel, il fondo alternativo sposta il 90° percentile in entrambe le direzioni, con valori da 0,013 a 0,038 mag. Il fondo alternativo resta una verifica di sensibilità.

La replica è identica byte per byte. I residui stimano la ripetibilità interna del campione. Una validazione assoluta richiede riferimenti fotometrici adatti alla banda e un campione di validazione distinto.
