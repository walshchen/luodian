"""Build per-student 錄取 (校+科組) × 個別序位 tables for 正式免試 (113-115) and 試模擬 (110-114 cohorts).
Excludes special-status and 體育班 students."""
import pandas as pd, numpy as np, re, json
U = '/mnt/user-data/uploads/入學/'
sim = pd.read_pickle('/home/claude/simwork/sim_clean.pkl')

def num(x):
    try: return int(float(str(x).strip()))
    except: return np.nan

def hdr(f, sh, key):
    raw = pd.read_excel(U + f, sh, header=None, dtype=str)
    i = next(i for i in range(8) if key in ' '.join(map(str, raw.iloc[i].values)) and '座號' in ' '.join(map(str, raw.iloc[i].values)))
    d = raw.iloc[i + 1:].copy(); d.columns = [str(c).replace('\n', '') for c in raw.iloc[i]]
    return d

def regflags(f):
    d = pd.read_excel(U + f, 'Student', dtype=str)
    sp = (d[['學生身分', '學生報名身分', '身心障礙']].fillna('0').apply(lambda c: c.str.strip()) != '0').any(axis=1)
    return {(num(c) % 100, num(s)): bool(v) for c, s, v in zip(d['班級'], d['座號'], sp)}

rows = []
# ---------- 正式 ----------
# 113
d = hdr('113T.多元入學【a】試模擬/【05】成績+放榜結果/113會考(0字頭)個別序位統計.xlsx', '依學校排列', '序位(前)')
reg = regflags('112T.多元入學【e】免試入學/報名報名/113免試學生資料_0字頭.xlsx')
for _, r in d.iterrows():
    if str(r['管道名稱']).strip() != '分區免試': continue
    c, s = num(r['班級']), num(r['座號'])
    rows.append(('正式', 113, c, s, str(r['錄取學校名稱']), str(r['錄取科班名稱']), num(r['序位(前)']), num(r['序位(後)']), reg.get((c, s), False)))
# 114 / 115
for y, fa, fs, fr in [
    (114, '113T.多元入學【e】免試入學/放榜嘍/錄取結果_114免試入學(整理).xlsx', '113T.多元入學【b】會考/114會考成績/1字頭【會考】個人序位.xlsx', '113T.多元入學【e】免試入學/匯入_114免試比序積分學生資料.xlsx'),
    (115, '114T.多元入學【e】免試入學/放榜/錄取結果_115免試入學(整理).xlsx', '114T.多元入學【e】免試入學/放榜/115免試個人序位.xlsx', '114T.多元入學【e】免試入學/115免試_學生資料匯入_2字頭645人.xlsx')]:
    a = hdr(fa, 0, '錄取學校'); s_ = hdr(fs, 0, '個人序位')
    reg = regflags(fr)
    S = {(num(c) % 100, num(z)): (num(p), num(q)) for c, z, p, q in zip(s_['班級'], s_['座號'], s_['個人序位（前）'], s_['個人序位（後）'])}
    for _, r in a.iterrows():
        c, z = num(r['班級']) % 100 if not pd.isna(num(r['班級'])) else np.nan, num(r['座號'])
        p, q = S.get((c, z), (np.nan, np.nan))
        rows.append(('正式', y, c, z, str(r['錄取學校']), str(r['錄取學校科組']), p, q, reg.get((c, z), False)))

# ---------- 試模擬 (cohort year) ----------
# 110
d = hdr('111多元入學/宣導資料/@@@歷年試模擬&會考推估表/110年試模擬入學個別序位統計.xlsx', '110校排', '錄取校')
for _, r in d.iterrows():
    rows.append(('試模擬', 110, num(r['班級']) % 100, num(r['座號']), str(r['錄取校']), str(r['錄取科序']), num(r['個別序位(前)']), num(r['個別序位(後)']), None))
# 111
d = hdr('112T.多元入學【a】試模擬/111學年度試模擬(9字頭)/8字頭資料/8字頭序位等第(new!!.xlsx', '工作表1', '錄取學校科組')
pc = [c for c in d.columns if c.startswith('個別序位')]
for _, r in d.iterrows():
    if str(r['分發結果']).strip() != '錄取': continue
    rows.append(('試模擬', 111, num(r['班級']) % 100, num(r['座號']), str(r['錄取學校']), str(r['錄取學校科組']), num(r[pc[0]]), num(r[pc[1]]), None))
# 112
a = hdr('112T.多元入學【a】試模擬/111學年度試模擬(9字頭)/成績/數學修改後成績及榜單/榜單/034504市立建國國中_錄取資料20230213.xlsx', '工作表1', '錄取學校科組')
s_ = hdr('112T.多元入學【a】試模擬/111學年度試模擬(9字頭)/成績/校排_數學修改(含序位).xlsx', 0, '個別序位')
S = {(num(c), num(z)): (num(p), num(q)) for c, z, p, q in zip(s_['班級'], s_['座號'], s_['個別序位(前)'], s_['個別序位(後)'])}
for _, r in a.iterrows():
    if str(r['分發結果']).strip() != '錄取': continue
    c, z = num(r['班級']), num(r['座號']); p, q = S.get((c, z), (np.nan, np.nan))
    rows.append(('試模擬', 112, c, z, str(r['錄取學校']), str(r['錄取學校科組']), p, q, None))
# 113
d = hdr('112T.多元入學【a】試模擬/112學年度試模擬(0字頭)/【05】0字頭試模擬成績＋放榜/分發結果/試模擬第二次放榜+序位.xlsx', 0, '錄取學校科組')
for _, r in d.iterrows():
    rows.append(('試模擬', 113, num(r['班級']), num(r['座號']), str(r['錄取學校']), str(r['錄取學校科組']), num(r['個別序位(前)']), num(r['個別序位(後)']), None))
# 114
a = hdr('113T.多元入學【a】試模擬/【05】成績+放榜結果/建國國中_試模擬錄取資料(整理).xlsx', 0, '錄取學校科組')
s_ = hdr('113T.多元入學【a】試模擬/【05】成績+放榜結果/1字頭試模擬個人序位.xlsx', 0, '個別序位')
S = {(num(c) % 100, num(z)): (num(p), num(q)) for c, z, p, q in zip(s_['班級'], s_['座號'], s_['個別序位(前)'], s_['個別序位(後)'])}
for _, r in a.iterrows():
    c, z = num(r['班級']) % 100, num(r['座號']); p, q = S.get((c, z), (np.nan, np.nan))
    rows.append(('試模擬', 114, c, z, str(r['錄取學校']), str(r['錄取學校科組']), p, q, None))

D = pd.DataFrame(rows, columns=['src', 'year', 'cls', 'seat', 'school', 'dept', 'r0', 'r1', 'special'])
# special flags for 試模擬 from sim_clean (same cohort); 體育班 for all
SP = {(y, int(c), int(s)): (sp, pe) for y, c, s, sp, pe in zip(sim.year, sim.cls, sim.seat, sim['特殊'], sim['體育班']) if not pd.isna(c) and not pd.isna(s)}
PE = {y: int(sim[sim['體育班'] & (sim.year == y)].cls.iloc[0]) for y in sim.year.unique() if (sim['體育班'] & (sim.year == y)).any()}
PE[115] = 22
def flag(r):
    if r.src == '試模擬' or r.special is None:
        sp, pe = SP.get((r.year, r.cls, r.seat), (False, False))
    else:
        sp = bool(r.special); pe = False
    pe = pe or (r.cls == PE.get(r.year))
    return sp or pe
D['exclude'] = D.apply(flag, axis=1)
D = D[D.school.notna() & ~D.school.isin(['nan', 'None', ''])]
D.to_csv('/home/claude/luodian/data/students_dept.csv', index=False)
print(D.groupby(['src', 'year']).agg(n=('r1', 'size'), hasrank=('r1', lambda x: x.notna().sum()), excl=('exclude', 'sum')))
print(D.dept.value_counts().head(60))
print(D.school.value_counts().head(80))
