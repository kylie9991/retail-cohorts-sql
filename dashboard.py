import csv, json
from pathlib import Path
root = Path(__file__).parent
rows = list(csv.DictReader((root/'comparison.csv').open()))
source = (root/'template.html').read_text(encoding='utf8')
(root/'index.html').write_text(source.replace('/*DATA*/[]',json.dumps(rows)), encoding='utf8')
