import pandas as pd, numpy as np, json, re

D = pd.read_csv('/home/claude/luodian/data/students_dept.csv')
OLD = json.load(open('/home/claude/simwork/model.json'))
B = pd.read_csv('/home/claude/luodian/data/region_cutoffs.csv', dtype={'序位前': 'Int64', '序位後': 'Int64'})

PUBLIC = ['武陵高中', '中大壢中', '桃園高中', '陽明高中', '內壢高中', '永豐高中', '大溪高中', '壽山高中', '南崁高中', '大園高中',
          '平鎮高中', '楊梅高中', '觀音高中', '新屋高中', '龍潭高中', '羅浮高中', '中壢家商', '中壢高商', '北科桃農']
PRIVATE = ['新興高中', '振聲高中', '啟英高中', '育達高中', '永平工商', '治平高中', '至善高中', '大興高中', '光啟高中', '復旦高中',
           '成功工商', '方曙商工', '六和高中', '清華高中', '世紀綠能', '懷恩高中']
KEYS = [('中央大學', '中大壢中'), ('中大壢中', '中大壢中'), ('武陵', '武陵高中'), ('陽明', '陽明高中'), ('內壢', '內壢高中'), ('永豐', '永豐高中'),
        ('大溪', '大溪高中'), ('壽山', '壽山高中'), ('南崁', '南崁高中'), ('大園', '大園高中'), ('平鎮', '平鎮高中'), ('楊梅', '楊梅高中'),
        ('觀音', '觀音高中'), ('新屋', '新屋高中'), ('龍潭', '龍潭高中'), ('羅浮', '羅浮高中'), ('中壢家', '中壢家商'), ('中壢商', '中壢高商'),
        ('中壢高商', '中壢高商'), ('北科', '北科桃農'), ('北大附工', '北科桃農'), ('臺北科技', '北科桃農'), ('桃園農工', '北科桃農'),
        ('新興', '新興高中'), ('振聲', '振聲高中'), ('啟英', '啟英高中'), ('育達', '育達高中'), ('永平', '永平工商'), ('治平', '治平高中'),
        ('至善', '至善高中'), ('大興', '大興高中'), ('光啟', '光啟高中'), ('復旦', '復旦高中'), ('成功', '成功工商'), ('方曙', '方曙商工'),
        ('六和', '六和高中'), ('清華', '清華高中'), ('世紀', '世紀綠能'), ('懷恩', '懷恩高中'), ('桃園高', '桃園高中'), ('桃園高中', '桃園高中')]

def school(s):
    s = str(s)
    for k, v in KEYS:
        if k in s:
            return v + ('進修部' if '進修部' in s else '')
    return None

GROUP = {}
for _, r in pd.read_excel('/mnt/user-data/uploads/入學/111多元入學/宣導資料/@@@歷年試模擬&會考推估表/110年試模擬入學個別序位統計.xlsx', '校科').iterrows():
    GROUP.setdefault(str(r['科名']).strip(), str(r['群']).strip())
GROUP.update({'應用英語科': '外語群', '應用日語科': '外語群', '綜合高中': '綜合高中', '普通科': '普通科', '電機工程科': '電機與電子類',
              '護理科': '護理類', '國際文憑課程(IBDP)專班': '普通科'})

def dept(d):
    d = str(d).strip()
    if d in ('nan', '', 'None'): return None
    night = '(夜間班)' in d
    base = d.replace('(夜間班)', '')
    return base, night

def grp(base):
    return GROUP.get(base)

# ---------- own student data -> cutoffs ----------
D['sch'] = D.school.map(school)
D = D[D.sch.notna() & ~D.exclude & D.r1.notna()]
D['dd'] = D.dept.map(dept)
D = D[D.dd.notna()]
D['base'] = D.dd.map(lambda x: x[0]); D['night'] = D.dd.map(lambda x: x[1])
D.loc[D.night, 'sch'] = D.loc[D.night, 'sch'].where(D.loc[D.night, 'sch'].str.endswith('進修部'), D.loc[D.night, 'sch'] + '進修部')
D['key'] = D.sch + '｜' + D.base

def cut(v):
    v = sorted(v, reverse=True)
    if len(v) >= 3 and v[0] - v[1] > max(1500, 0.25 * v[1]): v = v[1:]
    return int(v[0])

own = {}
for (src, y, k), g in D.groupby(['src', 'year', 'key']):
    own[(src, int(y), k)] = (cut(g.r1.tolist()), len(g), int(g.r0.min()))

# ---------- 區域預測 (正式 113-115) ----------
AB = {'電機': '電機科', '電子': '電子科', '機械': '機械科', '化工': '化工科', '畜保': '畜產保健科', '動力': '動力機械科', '動機': '動力機械科',
      '生產': '生物產業機電科', '生物': '生物產業機電科', '模具': '模具科', '汽車': '汽車科', '園藝': '園藝科', '農經': '農場經營科',
      '綜合': '綜合高中', '綜高': '綜合高中', '多枚': '多媒體設計科', '商經': '商業經營科', '資處': '資料處理科', '國貿': '國際貿易科',
      '應英': '應用英語科', '廣設': '廣告設計科', '家政': '家政科', '流行': '流行服飾科', '服飾': '流行服飾科', '資訊': '資訊科'}
PRE = {'北科': '北科桃農', '壢商': '中壢高商', '家商': '中壢家商', '壽山': '壽山高中', '龍潭': '龍潭高中', '振聲': '振聲高中', '楊梅': '楊梅高中'}
site = {}   # (year,key) -> {'ok': max 可錄取 序後, 'no': min 未錄取 序前}
for _, r in B.iterrows():
    n = r['名稱']
    if n.endswith('高中') and n not in ('壢商綜高',):
        s = '中大壢中' if n == '中壢高中' else n; d = '普通科'
    else:
        s = PRE[n[:2]]; d = AB[n[2:]]
    k = (int(r['年']), s + '｜' + d)
    e = site.setdefault(k, {})
    if pd.isna(r['序位後']): continue
    if r['結果'] == 'Y': e['ok'] = max(e.get('ok', 0), int(r['序位後']))
    else: e['no'] = min(e.get('no', 10**6), int(r['序位前']))


def fit(e, N):
    h = e['h']; src = e['src']
    rel = {y: c for y, c in h.items() if src.get(y) != '個案1'}
    if not rel: rel = dict(h)
    ys = np.array(sorted(rel)); cs = np.array([rel[y] for y in ys], float)
    w = 1 + 0.5 * (ys - ys.min()); mu = float(np.exp(np.average(np.log(cs), weights=w)))
    # single-case years are lower bounds: only let them raise the estimate
    lb = [c for y, c in h.items() if src.get(y) == '個案1' and c > mu and y in N]
    if lb and len(rel) < len(h):
        ys = np.array(sorted(list(rel) + [y for y, c in h.items() if src.get(y) == '個案1' and c > mu]))
        cs = np.array([h[y] for y in ys], float); w = 1 + 0.5 * (ys - ys.min())
        mu = float(np.exp(np.average(np.log(cs), weights=w)))
    sd = float(np.sqrt(np.average((np.log(cs) - np.log(mu)) ** 2, weights=w))) if len(ys) > 1 else 0
    e['mu'] = round(mu); e['sd'] = round(min(max(sd, 0.08 if len(ys) >= 3 else 0.14), 0.35), 3)
    e['open'] = sum(1 for y, c in h.items() if y in N and c >= 0.95 * N[y]) * 2 >= len(h)
    e['yrs'] = len(h); e['thin'] = all(v == '個案1' for v in src.values())

def build(src, years, extra):
    keys = {k for (s, y, k) in own if s == src} | {k for (y, k) in extra}
    out = []
    for k in sorted(keys):
        sch, d = k.split('｜')
        hist = {}; srcs = {}
        for y in years:
            c = None; tag = []
            o = own.get((src, y, k))
            if o: c = o[0]; tag.append('個案' if o[1] >= 2 else '個案1')
            e = extra.get((y, k))
            if e and 'ok' in e and (c is None or e['ok'] > c): c = e['ok']; tag.append('區域')
            elif e and 'ok' in e: tag.append('區域')
            if c: hist[y] = c; srcs[y] = '+'.join(tag)
        if not hist: continue
        mu = 0; sd = 0
        base = d
        g = '普通科' if d == '普通科' else ('綜合高中' if d == '綜合高中' else grp(base))
        pub = sch.replace('進修部', '') in PUBLIC
        typ = ('公立' if pub else '私立') + ('普通科' if d == '普通科' else ('綜合高中' if d == '綜合高中' else '專業群科'))
        noadm = {y: extra[(y, k)]['no'] for y in years if (y, k) in extra and 'no' in extra[(y, k)]}
        out.append(dict(k=k, s=sch, d=d, grp=g or '其他', t=typ, mu=round(mu), sd=round(sd, 3), h=hist, src=srcs, no=noadm,
                        n=sum(own.get((src, y, k), (0, 0))[1] for y in years)))
    return sorted(out, key=lambda m: m['mu'])

# 正式: add old 普通科/綜合 hist 110-112 from previous model (already merged with site)
FORM = build('正式', [113, 114, 115], site)
byk = {m['k']: m for m in FORM}
for m in OLD:
    if m['d'] not in ('普通科', '綜合高中'): continue
    k = m['k']
    old = {int(y): c for y, c in m['hist'].items() if int(y) <= 112}
    if not old: continue
    if k in byk:
        e = byk[k]; e['h'] = {**old, **e['h']}; e['src'].update({y: '個案' for y in old})
    else:
        sch = m['s']; typ = ('公立' if sch in PUBLIC else '私立') + m['d']
        e = dict(k=k, s=sch, d=m['d'], grp=m['d'], t=typ, h=old, src={y: '個案' for y in old}, no={}, n=m['n']); FORM.append(e); byk[k] = e
FORM = sorted(FORM, key=lambda m: m['mu'])
SIM = build('試模擬', [110, 111, 112, 113, 114], {})

meta = {
    '正式': dict(years=[110, 111, 112, 113, 114, 115], N={110: 17308, 111: 16450, 112: 17376, 113: 16515, 114: 14967, 115: 16206}, target=116, N116=19206),
    '試模擬': dict(years=[110, 111, 112, 113, 114], N={110: 21038, 111: 20806, 112: 21114, 113: 20463, 114: 18483})}
NF = {110: 17308, 111: 16450, 112: 17376, 113: 16515, 114: 14967, 115: 16206}
NS = {110: 21038, 111: 20806, 112: 21114, 113: 20463, 114: 18483}
for e in FORM: fit(e, NF)
for e in SIM: fit(e, NS)
FORM = sorted([e for e in FORM if not e['thin'] or e['open']], key=lambda m: m['mu']); SIM = sorted([e for e in SIM if not e['thin'] or e['open']], key=lambda m: m['mu'])
json.dump({'正式': FORM, '試模擬': SIM, 'meta': meta}, open('/home/claude/luodian/data/db.json', 'w'), ensure_ascii=False)
for nm, M in [('正式', FORM), ('試模擬', SIM)]:
    print(nm, len(M), 'thin', sum(m['thin'] for m in M), 'open', sum(m['open'] for m in M))
    for m in M[:45]: print(' ', m['t'], m['grp'], m['k'], m['mu'], m['sd'], m['open'], m['h'], m['src'])
