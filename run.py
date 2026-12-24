import duckdb, pathlib
con = duckdb.connect('zippto.duckdb')
con.execute(pathlib.Path('sql/01_clean.sql').read_text())
out = []
for i, q in enumerate([q for q in pathlib.Path('sql/02_questions.sql').read_text().split(';') if q.strip()], 1):
    out.append(f"## Q{i}\n```sql\n{q.strip().split(chr(10),1)[1]};\n```\n```\n{con.execute(q).df().to_string(index=False)}\n```\n")
pathlib.Path('outputs/answer_table.md').write_text('\n'.join(out))
for t in ['orders', 'store_nights', 'assignment']:
    con.execute(f"COPY {t} TO 'outputs/{t}.parquet' (FORMAT parquet)")
ue = con.execute(pathlib.Path('sql/03_unit_economics.sql').read_text()).df()
ue.to_csv('outputs/unit_economics.csv', index=False)
print('\n'.join(out))
print(ue.to_string(index=False))
