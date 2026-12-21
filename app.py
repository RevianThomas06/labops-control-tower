import argparse, csv, json, random, sqlite3, re
from datetime import date, timedelta
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

ROOT = Path(__file__).resolve().parent
DB = ROOT / 'warehouse.db'
FIELDS = ['sample_id','site','received','reported','sla_days','expected_fee','invoiced']
SITES = ['Chennai North','Chennai South','Chennai West']

def generate(path):
    rng = random.Random(57)
    with open(path, 'w', newline='') as f:
        w = csv.writer(f); w.writerow(FIELDS)
        rows = []
        for i in range(180):
            dt = date(2026,10,1)+timedelta(days=i//3)
            gap = rng.randrange(7); fee = rng.choice([850,1200,1800,2650])
            reported = '' if rng.random()<.16 else (dt+timedelta(days=gap)).isoformat()
            invoice = '' if not reported else fee+rng.choice([0,0,0,0,-100,150])
            rows.append([f'S-{i+1:04}',SITES[i%3],dt.isoformat(),reported,3,fee,invoice])
        w.writerows(rows)
        w.writerow(rows[2]); w.writerow(['S-0181','Unknown','2026-10-15','',3,900,''])
        w.writerow(['S-0182',SITES[0],'2026-11-13','2026-11-11',3,900,900])

def ingest(source, dest):
    with open(source, newline='', encoding='utf-8-sig') as f, sqlite3.connect(dest) as db:
        r = csv.DictReader(f)
        if not set(FIELDS).issubset(r.fieldnames or []): raise ValueError('CSV is missing required columns')
        db.executescript("""CREATE TABLE IF NOT EXISTS samples(id TEXT PRIMARY KEY, site TEXT NOT NULL,
          received TEXT NOT NULL, reported TEXT, sla INTEGER NOT NULL, expected INTEGER NOT NULL, invoice INTEGER);
          CREATE TABLE IF NOT EXISTS rejects(line INTEGER, id TEXT, reason TEXT);
          CREATE INDEX IF NOT EXISTS by_site_date ON samples(site,received);""")
        db.execute('DELETE FROM samples'); db.execute('DELETE FROM rejects')
        for row in r:
            sid = row.get('sample_id')
            try:
                if not sid or not re.fullmatch(r'S-\d+',sid): raise ValueError('Invalid sample ID')
                if row['site'] not in SITES: raise ValueError('Unknown site')
                start = date.fromisoformat(row['received'])
                end = date.fromisoformat(row['reported']) if row['reported'] else None
                if end and end<start: raise ValueError('Report precedes intake')
                sla, expected = int(row['sla_days']), int(row['expected_fee'])
                invoice = int(row['invoiced']) if row['invoiced'] else None
                if not 1<=sla<=30 or min(expected,invoice if invoice is not None else 0)<0:
                    raise ValueError('Invalid SLA or amount')
                if invoice is not None and not end: raise ValueError('Invoice without completed report')
                db.execute('INSERT INTO samples VALUES (?,?,?,?,?,?,?)',
                    (sid,row['site'],start.isoformat(),end.isoformat() if end else None,sla,expected,invoice))
            except sqlite3.IntegrityError:
                db.execute('INSERT INTO rejects VALUES (?,?,?)',(r.line_num,sid,'Duplicate sample ID'))
            except (ValueError,TypeError) as exc:
                db.execute('INSERT INTO rejects VALUES (?,?,?)',(r.line_num,sid,str(exc)))

def metrics(path, site='', start='', end='', asof='2026-12-05'):
    for val in (start,end,asof):
        if val and date.fromisoformat(val).isoformat()!=val: raise ValueError('Use YYYY-MM-DD')
    if site and site not in SITES: raise ValueError('Unknown site')
    if start and end and start>end: raise ValueError('Start must precede end')
    where, params = ['received<=?'],[asof]
    for col, val in [('site = ?',site),('received >= ?',start),('received <= ?',end)]:
        if val: where.append(col); params.append(val)
    with sqlite3.connect(path) as db:
        db.row_factory=sqlite3.Row
        sql="""WITH basis AS (
          SELECT *, CASE WHEN reported<=? THEN reported END AS done FROM samples WHERE """+' AND '.join(where)+"""
        ), flags AS (
          SELECT *, CASE WHEN julianday(COALESCE(done,?))-julianday(received)>sla THEN 1 ELSE 0 END late,
            CASE WHEN done IS NOT NULL AND (invoice IS NULL OR invoice<>expected) THEN 1 ELSE 0 END billing
          FROM basis
        ) """
        args=[asof,*params,asof]
        summary=dict(db.execute(sql+"""SELECT COUNT(*) total, COUNT(done) completed,
           COUNT(*)-COUNT(done) open, COALESCE(SUM(late),0) late,
           COALESCE(SUM(billing),0) billing,
           COALESCE(SUM(CASE WHEN done IS NOT NULL THEN expected-COALESCE(invoice,0) ELSE 0 END),0) net_gap
           FROM flags""",args).fetchone())
        trend=[dict(x) for x in db.execute(sql+"""SELECT substr(received,1,7) month,COUNT(*) total,
           SUM(late) late FROM flags GROUP BY month ORDER BY month""",args)]
        issues=[dict(x) for x in db.execute(sql+"""SELECT id,site,received,done,late,billing,expected,
                 CASE WHEN done IS NOT NULL THEN invoice END invoice,
                 MAX(0, CAST(julianday(COALESCE(done,?))-julianday(received) AS INTEGER)-sla) AS days_late
           FROM flags WHERE late=1 OR billing=1 ORDER BY days_late DESC,received,id""",[*args,asof])]
        rejects=[dict(x) for x in db.execute('SELECT * FROM rejects ORDER BY line')]
    return dict(summary=summary,trend=trend,issues=issues,rejects=rejects,asof=asof)

class Handler(SimpleHTTPRequestHandler):
    def __init__(self,*args,**kwargs):
        super().__init__(*args,directory=str(ROOT/'web'),**kwargs)
    def do_GET(self):
        u=urlsplit(self.path)
        if u.path!='/api/metrics': return super().do_GET()
        try:
            q=parse_qs(u.query)
            data=metrics(DB,*[q.get(k,[''])[0] for k in ('site','start','end')],q.get('asof',['2026-12-05'])[0])
            status=200
        except ValueError as err:
            status,data=400,{'error':str(err)}
        buf=json.dumps(data).encode()
        self.send_response(status); self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(buf))); self.end_headers(); self.wfile.write(buf)

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--port',type=int,default=8000)
    p.add_argument('--csv',type=Path); args=p.parse_args()
    src=args.csv or ROOT/'sample.csv'
    if not args.csv: generate(src)
    ingest(src,DB)
    print(f'Open http://127.0.0.1:{args.port}',flush=True)
    ThreadingHTTPServer(('127.0.0.1',args.port),Handler).serve_forever()

