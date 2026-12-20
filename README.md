# Masterarbeit 

Datengrundlage: Schweizerische Lohnstrukturerhebung (LSE) des BFS, Wellen 2008–2024.

## Struktur

```
MA/
├── 01_data/                  # NICHT versioniert (siehe .gitignore)
│   ├── rawData/              # Original-Lieferung BFS, wird nie überschrieben
│   │   └── doc/              # Codebook, Variablenbeschreibung
│   ├── intermediateData/     # Zwischenstände (z. B. Parquet, gemergte ISCO)
│   └── processedData/        # finale Analysedatensätze
├── 02_code/
│   ├── utils/                # gemeinsame Helfer (paths.py, …)
│   └── 01_….py, 02_….py      # Pipeline-Skripte, nummeriert in Ausführungsreihenfolge
├── 03_notebooks/             # Exploration
├── 04_output/
│   ├── figures/
│   └── tables/
├── 05_thesis/                # Text der Arbeit
├── requirements.txt
└── README.md
```

## Daten

Die LSE-Mikrodaten unterliegen dem Datennutzungsvertrag mit dem BFS und werden **nicht** ins Repo geladen. `01_data/` ist komplett per `.gitignore` ausgeschlossen, nur die leere Ordnerstruktur (`.gitkeep`) ist versioniert.

Nach dem Klonen die Rohdaten manuell nach `01_data/rawData/` kopieren:

| Datei | Wellen | Inhalt |
|---|---|---|
| `LSE{Jahr}_Base.csv` (2008/2010: `_BASE`) | 2008–2024 | Hauptdatensatz, Trennzeichen `;` |
| `LSE{Jahr}_ISCO19v2_3.csv` | 2012–2022 | ISCO-19 3-Steller, Merge über `id` / `ID` (2024: bereits im Base-File) |
| `doc/` | – | Codebook 2012–2024, Variablenbeschreibung 1994–2010 |

## Setup

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
nbstripout --install   # entfernt Notebook-Outputs beim Commit → keine Mikrodaten im Repo
```

Check, ob alle Pfade stimmen:

```bash
python 02_code/utils/paths.py
```

## Pfade

Alle Pfade sind zentral in `02_code/utils/paths.py` definiert:

```python
import pandas as pd
from utils.paths import lse_base_file, INTERMEDIATE_DATA_DIR

df = pd.read_csv(lse_base_file(2024), sep=";")
```

In Notebooks (aus `03_notebooks/`) vorher:

```python
import sys; sys.path.insert(0, "../02_code")
```

## Pipeline

```bash
python 02_code/01_load_lse.py   # CSV → intermediateData/lse_harmonisiert_{Jahr}.parquet
python 02_code/02_plausi.py     # Plausi-Flags → intermediateData/lse_plausi_{Jahr}.parquet
python 02_code/03_placebo.py    # Placebo-Check: Selbsttest + Split-Test («--modus scharf» nur ausdrücklich)
```

Daten im Notebook: `from utils.lse import read_waves; lse = read_waves(stage="plausi")`. Was wann gemacht wurde, steht in `PROTOCOL.md`.

## Konventionen

- Skripte in `02_code/` laufen in Nummernreihenfolge und lesen/schreiben nur über `utils.paths`.
- `rawData/` ist read-only; alles Abgeleitete landet in `intermediateData/` oder `processedData/`.
- Notebooks sind zum Explorieren; was bleibt, wandert in ein Skript.
