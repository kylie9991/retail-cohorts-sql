from pathlib import Path
from urllib.request import urlretrieve
import hashlib
import pandas as pd
import numpy as np

root = Path(__file__).resolve().parent
raw = root / 'uci.zip'
if not raw.exists():
    urlretrieve('https://archive.ics.uci.edu/static/public/352/online+retail.zip',raw)
if hashlib.sha256(raw.read_bytes()).hexdigest() != 'f5385cbb54bbebf7196389109c6b0621faab0c304e3702548165e71c84aede8b':
    raise ValueError('Source changed. Review before running.')
import sqlite3,zipfile
with zipfile.ZipFile(raw) as z:
    data=pd.read_excel(z.open('Online Retail.xlsx'),usecols=['InvoiceNo','InvoiceDate','Quantity','UnitPrice','CustomerID'])
assert len(data)==541909 and not data.InvoiceDate.isna().any()
lines=pd.DataFrame(dict(invoice=data.InvoiceNo.astype(str),day=data.InvoiceDate.dt.strftime('%Y-%m-%d'),
                        buyer=data.CustomerID.astype('Int64'),qty=data.Quantity,price=data.UnitPrice))
db=sqlite3.connect(':memory:')
lines.to_sql('lines',db,index=False)
db.executescript((root/'analysis.sql').read_text(encoding='utf8'))
matrix=pd.read_sql('SELECT * FROM retention',db)
rates=pd.read_sql('SELECT * FROM repeat_rates ORDER BY cohort,days',db)
assert len(matrix)==78 and (matrix.query('k==0').pct==100).all()
visits=pd.read_sql('SELECT * FROM visits ORDER BY buyer,day',db)
assert matrix.query('k==0').n.sum()==visits.buyer.nunique()
# Independent pandas reconciliation
visits['day']=pd.to_datetime(visits.day)
days=visits.groupby('buyer').day
first=days.min()
second=visits[visits.groupby('buyer').cumcount()==1].set_index('buyer').day
for r in rates.query("cohort=='All'").itertuples():
    eligible=first[first+pd.Timedelta(days=r.days)<='2011-11-30']
    assert len(eligible)==r.n and ((second.reindex(eligible.index)-eligible).dt.days<=r.days).sum()==r.returns
matrix.to_csv(root/'retention.csv',index=False)
rates.to_csv(root/'repeat.csv',index=False)
print(len(lines),lines.buyer.isna().sum(),len(visits),len(first),rates.tail(3))
