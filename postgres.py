"""Use a disposable session. PGHOST, PGDATABASE, PGUSER and .pgpass are supported."""
import psycopg
from analysis import root, lines, rates, pd

with psycopg.connect("") as db, db.cursor() as cur:
    cur.execute("CREATE TEMP TABLE lines(invoice text, day date, buyer int, qty int, price numeric)")
    with cur.copy("COPY lines FROM STDIN WITH (FORMAT CSV)") as copy:
        for i in range(0, len(lines), 25000):
            copy.write(lines.iloc[i:i+25000].to_csv(index=False, header=False, lineterminator="\n"))
    cur.execute((root/"cohorts.pg.sql").read_text(encoding="utf8"))
    cur.execute("SELECT * FROM comparison ORDER BY panel, cohort, days")
    result = pd.DataFrame(cur.fetchall(), columns=[c.name for c in cur.description])
    check = result.query("panel=='available'")[rates.columns].reset_index(drop=True)
    check['pct'] = check.pct.astype(float)
    pd.testing.assert_frame_equal(check, rates, check_dtype=False)
    result.to_csv(root/"comparison.csv",index=False,lineterminator="\n")
    print(result.query("cohort=='All'").to_string(index=False))
import dashboard
