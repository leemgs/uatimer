#!/usr/bin/env python3
"""Regenerate the SVG charts in docs/figures/ (standard library only): python3 docs/figures/make_figures.py

Every value is transcribed from the author-side revision/audit reports in docs/ (file and section next to
each chart) or tallied from a table in one of them (marked "산출 / tallied"). These are reported
simulator, tool, emulator and formal-check outputs — not physical-device measurements, and not a
journal decision. Nothing outside docs/ is read or changed."""
import collections, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import svgchart as S
# ---- extra chart types built on svgchart's frame (same styles, same a11y) ----
from svgchart import _wrap, _fmt, E, PAL


def _tw(s, px=11):
    return sum(px * (1.0 if ord(c) > 0x2e80 else 0.62 if c.isupper() or c.isdigit() else 0.56) for c in s)


def limit_bars(title, labels, values, limit, limit_label, unit='', source=None, w=720, h=320, colors=None):
    """Vertical bars plus a dashed reference line (e.g. a word limit)."""
    n = len(values); top, bot, left = 56, 60, 40; ph = h - top - bot
    mx = max(max(values), limit) * 1.08 or 1; bw = (w - left - 20) / n
    Y = lambda v: top + ph - ph * v / mx
    out = [f'<line class="ax" x1="{left}" y1="{top+ph}" x2="{w-10}" y2="{top+ph}"/>']
    for i, (lab, v) in enumerate(zip(labels, values)):
        x = left + i * bw + bw * 0.15; y = Y(v); c = (colors or PAL)[i % len(colors or PAL)]
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw*0.7:.1f}" height="{top+ph-y:.1f}" rx="4" fill="{c}"><title>{E(str(lab))}: {_fmt(v)}{E(unit)}</title></rect>')
        out.append(f'<text class="v" x="{x+bw*0.35:.1f}" y="{y-5:.1f}" text-anchor="middle">{_fmt(v)}{E(unit)}</text>')
        out.append(f'<text class="l" x="{x+bw*0.35:.1f}" y="{top+ph+18}" text-anchor="middle">{E(str(lab))}</text>')
    ly = Y(limit); lw = _tw(limit_label)
    out.append(f'<line x1="{left}" y1="{ly:.1f}" x2="{w-10}" y2="{ly:.1f}" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="6 4"/>')
    out.append(f'<line x1="{w-lw-44:.1f}" y1="38" x2="{w-lw-18:.1f}" y2="38" stroke="#dc2626" stroke-width="1.5" stroke-dasharray="6 4"/>')
    out.append(f'<text class="s" x="{w-12}" y="42" text-anchor="end" style="fill:#dc2626">{E(limit_label)}</text>')
    desc = f'{title}: ' + ', '.join(f'{l} {_fmt(v)}{unit}' for l, v in zip(labels, values)) + f'; {limit_label}'
    return _wrap(w, h, title, ''.join(out), source, desc)


def diverging(title, labels, values, unit='%', source=None, w=720, labw=250, neg='#2563eb', pos='#dc2626', legend=None):
    """Horizontal bars around a zero line; negative to the left, positive to the right."""
    row = 30; top = 50 + (18 if legend else 0); h = top + row * len(values) + 40
    mx = max(abs(v) for v in values) or 1; pw = (w - labw - 30) / 2; zx = labw + pw
    out = [f'<line class="ax" x1="{zx:.1f}" y1="{top-6}" x2="{zx:.1f}" y2="{top+row*len(values)}"/>']
    if legend:
        out.append(f'<rect x="{labw}" y="{top-24}" width="12" height="12" rx="2" fill="{neg}"/><text class="s" x="{labw+16}" y="{top-14}">{E(legend[0])}</text>')
        out.append(f'<rect x="{zx+10:.1f}" y="{top-24}" width="12" height="12" rx="2" fill="{pos}"/><text class="s" x="{zx+26:.1f}" y="{top-14}">{E(legend[1])}</text>')
    for i, (lab, v) in enumerate(zip(labels, values)):
        y = top + i * row; bl = (pw - 40) * abs(v) / mx; c = neg if v < 0 else pos
        x = zx - bl if v < 0 else zx
        out.append(f'<text class="l" x="{labw-8}" y="{y+17}" text-anchor="end">{E(str(lab))}</text>')
        out.append(f'<rect x="{x:.1f}" y="{y+4}" width="{max(bl,1):.1f}" height="{row-10}" rx="4" fill="{c}"><title>{E(str(lab))}: {v:+g}{E(unit)}</title></rect>')
        tx = x - 6 if v < 0 else x + bl + 6; anc = 'end' if v < 0 else 'start'
        out.append(f'<text class="v" x="{tx:.1f}" y="{y+18}" text-anchor="{anc}">{v:+g}{E(unit)}</text>')
    desc = f'{title}: ' + ', '.join(f'{l} {v:+g}{unit}' for l, v in zip(labels, values))
    return _wrap(w, h, title, ''.join(out), source, desc)


def grouped_hbars(title, labels, series, unit='', source=None, w=720, labw=200):
    """series: dict name -> values (one bar per series per label)."""
    names = list(series); k = len(names); bh = 12; gap = 10; grp = k * bh + gap
    top = 60; h = top + grp * len(labels) + 30
    mx = max(v for s in series.values() for v in s) or 1; pw = w - labw - 70; out = []
    for j, nm in enumerate(names):
        out.append(f'<rect x="{labw+j*160}" y="36" width="12" height="12" rx="2" fill="{PAL[j%len(PAL)]}"/><text class="s" x="{labw+j*160+16}" y="46">{E(nm)}</text>')
    for i, lab in enumerate(labels):
        y0 = top + i * grp
        out.append(f'<text class="l" x="{labw-8}" y="{y0+k*bh/2+4:.1f}" text-anchor="end">{E(str(lab))}</text>')
        for j, nm in enumerate(names):
            v = series[nm][i]; bl = pw * v / mx; y = y0 + j * bh
            out.append(f'<rect x="{labw}" y="{y}" width="{max(bl,1):.1f}" height="{bh-2}" rx="2" fill="{PAL[j%len(PAL)]}"><title>{E(str(lab))} · {E(nm)}: {_fmt(v)}{E(unit)}</title></rect>')
            out.append(f'<text class="s" x="{labw+bl+4:.1f}" y="{y+bh-3}">{_fmt(v)}</text>')
    desc = f'{title}: ' + '; '.join(f'{lab} ' + ', '.join(f'{nm} {_fmt(series[nm][i])}' for nm in names) for i, lab in enumerate(labels))
    return _wrap(w, h, title, ''.join(out), source, desc)


def bullets(title, rows, source=None, w=720, labw=230):
    """rows: (label, value, target, scale_max, unit, note). Bar = value, tick = target."""
    row = 44; top = 48; h = top + row * len(rows) + 30; pw = w - labw - 120; out = []
    for i, (lab, v, t, mx, unit, note) in enumerate(rows):
        y = top + i * row; c = PAL[i % len(PAL)]
        out.append(f'<text class="l" x="{labw-8}" y="{y+16}" text-anchor="end">{E(str(lab))}</text>')
        out.append(f'<rect class="card" x="{labw}" y="{y+4}" width="{pw}" height="16" rx="4"/>')
        out.append(f'<rect x="{labw}" y="{y+4}" width="{max(pw*v/mx,1):.1f}" height="16" rx="4" fill="{c}"><title>{E(str(lab))}: {_fmt(v)}{E(unit)}</title></rect>')
        if t is not None:
            tx = labw + pw * t / mx
            out.append(f'<line x1="{tx:.1f}" y1="{y}" x2="{tx:.1f}" y2="{y+24}" stroke="#dc2626" stroke-width="2.5"><title>target {_fmt(t)}{E(unit)}</title></line>')
        out.append(f'<text class="v" x="{labw+pw+8}" y="{y+17}">{_fmt(v)}{E(unit)}</text>')
        if note: out.append(f'<text class="s" x="{labw}" y="{y+36}">{E(note)}</text>')
    desc = f'{title}: ' + '; '.join(f'{r[0]} {_fmt(r[1])}{r[4]}' + (f' (target {_fmt(r[2])}{r[4]})' if r[2] is not None else '') for r in rows)
    return _wrap(w, h, title, ''.join(out), source, desc)


def steps(title, items, source=None, w=720, per=4):
    """Numbered step boxes in rows of `per`, with arrows; items: (head, sub)."""
    cw = (w - 24 - (per - 1) * 22) / per; rows = (len(items) + per - 1) // per; h = 50 + rows * 96 + 28; out = []
    for i, (hd, sub) in enumerate(items):
        r, c = divmod(i, per); x = 12 + c * (cw + 22); y = 44 + r * 96; col = PAL[i % len(PAL)]
        out.append(f'<rect class="card" x="{x:.1f}" y="{y}" width="{cw:.1f}" height="80" rx="10"/>')
        out.append(f'<circle cx="{x+20:.1f}" cy="{y+22}" r="12" fill="{col}"/><text class="v" x="{x+20:.1f}" y="{y+26}" text-anchor="middle" style="fill:#fff">{i+1}</text>')
        out.append(f'<text class="v" x="{x+40:.1f}" y="{y+27}">{E(hd)}</text>')
        for k, line in enumerate(str(sub).split('\n')[:3]):
            out.append(f'<text class="s" x="{x+12:.1f}" y="{y+48+k*14}">{E(line)}</text>')
        if c < per - 1 and i < len(items) - 1:
            out.append(f'<text class="v" x="{x+cw+11:.1f}" y="{y+44}" text-anchor="middle">→</text>')
    desc = f'{title}: ' + '; '.join(f'{i+1} {hd}' for i, (hd, _) in enumerate(items))
    return _wrap(w, h, title, ''.join(out), source, desc)


def heatmap(title, rlabels, clabels, grid, rtitle='', ctitle='', fmt='{:.2f}', source=None, w=720, labw=140):
    """grid[r][c] in [0,1]; darker = higher. Cell text shows the value."""
    nr, nc = len(rlabels), len(clabels); top = 74; cw = (w - labw - 30) / nc; ch = 36; h = top + nr * ch + 40; out = []
    out.append(f'<text class="s" x="{labw + (w-labw-30)/2:.1f}" y="44" text-anchor="middle">{E(ctitle)}</text>')
    out.append(f'<text class="s" x="12" y="{top-8}">{E(rtitle)}</text>')
    for j, cl in enumerate(clabels):
        out.append(f'<text class="l" x="{labw + j*cw + cw/2:.1f}" y="{top-8}" text-anchor="middle">{E(str(cl))}</text>')
    for i, rl in enumerate(rlabels):
        y = top + i * ch
        out.append(f'<text class="l" x="{labw-8}" y="{y+ch/2+4:.1f}" text-anchor="end">{E(str(rl))}</text>')
        for j in range(nc):
            v = grid[i][j]; a = max(0, min(1, v)); lo, hi = (219, 234, 254), (30, 58, 138)
            col = '#%02x%02x%02x' % tuple(round(lo[k] + (hi[k] - lo[k]) * a) for k in range(3))
            tc = '#ffffff' if a > 0.5 else '#1f2937'
            out.append(f'<rect x="{labw + j*cw + 1:.1f}" y="{y+1}" width="{cw-2:.1f}" height="{ch-2}" rx="4" fill="{col}"><title>{E(rtitle)} {E(str(rl))}, {E(ctitle)} {E(str(clabels[j]))}: {fmt.format(v)}</title></rect>')
            out.append(f'<text class="v" x="{labw + j*cw + cw/2:.1f}" y="{y+ch/2+4:.1f}" text-anchor="middle" style="fill:{tc}">{fmt.format(v)}</text>')
    desc = f'{title}: ' + '; '.join(f'{rtitle} {rl}: ' + ', '.join(fmt.format(x) for x in grid[i]) for i, rl in enumerate(rlabels))
    return _wrap(w, h, title, ''.join(out), source, desc)


def stacked_flow(title, labels, values, source=None, w=720, colors=None):
    """100% bar whose legend wraps onto as many lines as the label lengths need."""
    tot = sum(values) or 1; x = 12; pw = w - 24; out = []; lx, ly = 12, 94
    for i, (lab, v) in enumerate(zip(labels, values)):
        ww = pw * v / tot; c = (colors or PAL)[i % len(colors or PAL)]
        if v: out.append(f'<rect x="{x:.1f}" y="42" width="{ww:.1f}" height="30" fill="{c}"><title>{E(str(lab))}: {_fmt(v)} ({v/tot:.0%})</title></rect>')
        if ww > 60: out.append(f'<text class="v" x="{x+ww/2:.1f}" y="62" text-anchor="middle" style="fill:#fff">{_fmt(v)} · {v/tot:.0%}</text>')
        x += ww
        t = f'{lab} — {_fmt(v)}'; tw = _tw(t) + 34
        if lx + tw > w - 12 and lx > 12: lx, ly = 12, ly + 20
        out.append(f'<rect x="{lx}" y="{ly-10}" width="12" height="12" rx="2" fill="{c}"/><text class="s" x="{lx+16}" y="{ly}">{E(t)}</text>')
        lx += tw
    h = ly + 32
    desc = f'{title}: ' + ', '.join(f'{l} {_fmt(v)}' for l, v in zip(labels, values))
    return _wrap(w, h, title, ''.join(out), source, desc)


def intervals(title, rows, unit='%', source=None, w=720, labw=220, xmax=None):
    """Point estimate with a confidence interval per row: rows = (label, est, lo, hi)."""
    row = 40; top = 50; h = top + row * len(rows) + 50; pw = w - labw - 170
    mx = xmax or max(r[3] for r in rows) * 1.1 or 1; X = lambda v: labw + pw * v / mx; out = []
    for t in range(0, 6):
        v = mx * t / 5; x = X(v)
        out.append(f'<line class="ax" x1="{x:.1f}" y1="{top-4}" x2="{x:.1f}" y2="{top+row*len(rows)}" stroke-dasharray="2 4"/>')
        out.append(f'<text class="s" x="{x:.1f}" y="{top+row*len(rows)+16}" text-anchor="middle">{_fmt(round(v, 2))}{E(unit)}</text>')
    for i, (lab, est, lo, hi) in enumerate(rows):
        y = top + i * row + 18; c = PAL[i % len(PAL)]
        out.append(f'<text class="l" x="{labw-10}" y="{y+4}" text-anchor="end">{E(str(lab))}</text>')
        out.append(f'<line x1="{X(lo):.1f}" y1="{y}" x2="{X(hi):.1f}" y2="{y}" stroke="{c}" stroke-width="3"/>')
        for v in (lo, hi): out.append(f'<line x1="{X(v):.1f}" y1="{y-7}" x2="{X(v):.1f}" y2="{y+7}" stroke="{c}" stroke-width="2"/>')
        out.append(f'<circle cx="{X(est):.1f}" cy="{y}" r="5.5" fill="{c}"><title>{E(str(lab))}: {_fmt(est)}{E(unit)} (95% CI {_fmt(lo)}–{_fmt(hi)})</title></circle>')
        out.append(f'<text class="v" x="{labw+pw+10}" y="{y+4}">{_fmt(est)} [{_fmt(lo)}–{_fmt(hi)}]</text>')
    desc = f'{title}: ' + '; '.join(f'{r[0]} {_fmt(r[1])}{unit} (CI {_fmt(r[2])}–{_fmt(r[3])})' for r in rows)
    return _wrap(w, h, title, ''.join(out), source, desc)


def out(name, svg):
    S.save(os.path.join(HERE, name), svg)
def doc(name):
    return open(os.path.join(HERE, '..', name), encoding='utf-8').read()


# ---------------- hub ----------------
out('dashboard_r6.svg', S.kpis('MICPRO r6 as reported (2027-01-02)', [
    ('47', 'pages'), ('25 · 4', 'tables · figures'), ('36', 'references'), ('245 / 250', 'abstract words'),
    ('10 / 10', 'Z3 invariants proved'), ('0', 'gate-level mismatches'), ('57.4–61.0', 'pipelined Fmax (MHz)'), ('0', 'own board power runs')],
    source='revision_summary_r6_micpro_20270102.md §0, §1, §4, §5'))
vers = ['JSA r1', 'JSA r2', 'r3', 'r4 60p', 'r4 37p', 'r5', 'r5.1', 'r6']
# r1: iotj analysis "At a glance"; r2: r2 "At a glance"; r3: r3 header; r4 60p: r4 MICPRO header; r4 37p: r5 §1 (r4 5984bd8);
# r5: r5 §1; r5.1: r6 §1 baseline + r5.1 §3 (abstract 210); r6: r6 §1
out('pages_by_revision.svg', S.bars('Reported manuscript pages by revision (elsarticle preprint)', vers, [34, 38, 56, 60, 37, 40, 40, 47],
    source='iotj analysis · r2 · r3 · r4 MICPRO · r5 §1 · r6 §1 (two separate r4 summaries)',
    colors=['#94a3b8'] * 3 + ['#f59e0b', '#2563eb', '#2563eb', '#2563eb', '#16a34a']))
out('tables_figures_r4_r6.svg', grouped_hbars('Reported tables and figures, r4 (5984bd8) to r6', ['r4 · 37p', 'r5', 'r5.1', 'r6'],
    {'tables': [18, 21, 21, 25], 'figures': [2, 2, 2, 4]}, source='r5 §1 (r4 → r5) · r6 §1 (r5.1 → r6)', labw=110))
out('abstract_by_revision.svg', limit_bars('Reported abstract words by revision', vers, [242, 240, 239, 245, 199, 198, 210, 245], 250,
    'journal limit 250 words', source='same reports as the pages chart', colors=['#94a3b8'] * 3 + ['#2563eb'] * 5))
out('refs_by_revision.svg', S.bars('Reported references by revision', vers, [29, 31, 33, 35, 36, 36, 36, 36],
    source='same reports as the pages chart', colors=['#94a3b8'] * 3 + ['#16a34a'] * 5))
a = doc('reference_audit_2027-01-02_r3.md')
r4rows = [l.split('|') for l in a.splitlines() if re.match(r'\| *\d+ \| `', l)]
r4url = sum(1 for r in r4rows if 'HTTP 200' in r[5] and 'doi.org' not in r[5])
out('audits_verified.svg', grouped_hbars('Live reference audits: how each reference was verified', [
    'IoT-J · 2026-12-31', 'JSA r1 · 2027-01-02', 'JSA r2 · 2027-01-02', 'MICPRO r4 · 2027-01-02'],
    {'DOI (Crossref / DataCite)': [25, 25, 27, len(r4rows) - r4url], 'official URL / page': [4, 4, 4, r4url]},
    unit='', source='each audit\'s At a glance / Summary; MICPRO r4 split tallied from its table (산출)', labw=190))

# ---------------- r6 ----------------
out('r6_fmax_seeds.svg', limit_bars('r6 파이프라인 코어: seed별 Fmax (nextpnr, HX8K 타이밍 모델)', ['seed 1', 'seed 2', 'seed 3', 'seed 4', 'seed 5'],
    [57.40, 58.62, 59.52, 61.02, 59.67], 48, '목표 48 MHz', unit='', source='revision_summary_r6_micpro_20270102.md §2.1 (실리콘 측정 아님)'))
out('r6_fmax_vs_base.svg', bullets('기준 코어 vs 파이프라인 코어 Fmax (빨간 눈금 = 48 MHz)', [
    ('기준 코어 uatimer_core.v', 39.91, 48, 70, ' MHz', '5 seed 38.55–40.46 · 평균 39.91 (r5 §1) · 48 MHz 미클로즈'),
    ('파이프라인 uatimer_core_pipe.v', 59.25, 48, 70, ' MHz', '5 seed 57.40–61.02 · 평균 59.25 · 48 MHz 클로즈')],
    source='r5 §1 · r6 §1 (도구 출력, 보드 측정 아님)', labw=240))
out('r6_latency.svg', S.hbars('이벤트당 지연 (µs, 사이클 수 ÷ 클럭)', ['기준 79 cyc @16 MHz', '기준 79 cyc @24 MHz', '파이프 81 cyc @16 MHz', '파이프 81 cyc @24 MHz', '파이프 81 cyc @48 MHz'],
    [4.94, 3.29, 5.06, 3.38, 1.69], unit=' µs', source='r5 §1 이벤트 지연 행 · r6 §2.1 도착 시간', colors=['#94a3b8', '#94a3b8', '#2563eb', '#2563eb', '#16a34a'], labw=200))
out('r6_bootstrap.svg', intervals('짝지은 부트스트랩 95% CI: delay-matched oracle 대비 초과 에너지', [
    ('web', 15.94, 14.77, 17.18), ('sensing', 1.60, 1.59, 1.60), ('LoRaWAN 50 세션 (세션 평균)', 2.93, 2.44, 3.45)],
    source='revision_summary_r6_micpro_20270102.md §1 통계 행 · §2.4 (10,000회 재표집, 시뮬레이터 출력)'))
out('r6_checks.svg', S.kpis('r6 신규 검증 (보고값)', [
    ('10 / 10', 'Z3 불변식 unsat'), ('515.9 M', 'Q20.12 상태 전수 스캔'), ('1 ms', '스캔 최대 차이'), ('0', '파이프 RTL 불일치'),
    ('0', '게이트레벨 불일치'), ('1,272', 'LC (7,680의 16.6%)'), ('47', '쪽 · layout ok'), ('0', 'Overfull · undefined')],
    source='revision_summary_r6_micpro_20270102.md §4'))

# ---------------- r5 ----------------
# nRF9151 replay (r5 §1 "2차 파형 재생"): oracle 53,861.5 mJ; percentages as printed, except rows whose energy equals
# UATimer(duty) 53,849.6 mJ, whose −0.02% is computed here (산출).
out('r5_nrf9151_replay.svg', diverging('nRF9151 공개 파형 재생: oracle 대비 에너지 차 (%)', [
    'UATimer (duty 라벨)', 'fixed T_be (산출)', 'sliding (산출)', 'LR re-arming', 'spin', 'fixed 10 s', 'UATimer (balanced 라벨)', 'LR + floor'],
    [-0.02, -0.02, -0.02, 2.36, 3.04, 110.79, 198.02, 261.54], unit='%', legend=('oracle보다 적음', 'oracle보다 많음'),
    source='revision_summary_r5_micpro_20270102.md §1 (oracle 53,861.5 mJ = 측정 갭 적산)', labw=200))
out('r5_fpga_util.svg', bullets('r5 P&R 자원 사용률', [
    ('HX8K LC', 16.5, None, 100, '%', '1,267 / 7,680 LC'), ('UP5K LC (pack)', 24.0, None, 100, '%', '1,267 / 5,280 LC'),
    ('UP5K LUT4', 17.4, None, 100, '%', '920 LUT4'), ('HX8K SB_IO', 52.7, None, 100, '%', '135 / 256 (산출) · UP5K는 96개라 배치 불가')],
    source='revision_summary_r5_micpro_20270102.md §1 RTL·UP5K 행'))

# ---------------- r5.1 ----------------
out('r5_1_constant.svg', limit_bars('Theorem 2(a) 상수 (×10⁻³, qb/S² 단위)', ['1/2048 (r3·r4)', '1/512 (r5.1 주장)', '1/128 (r5 주장)'],
    [0.488, 1.953, 7.813], 2.310, '증명된 계수 0.002310', unit='', colors=['#94a3b8', '#16a34a', '#dc2626'],
    source='revision_summary_r5_1_micpro_20270102.md §0 (선 아래 = 증명됨, 위 = 증명 안 됨)'))
out('r5_1_curvature.svg', S.hbars('곡률 하한 c_min (q/b 단위)', ['r5 계산 (인자 누락)', 'r5.1 정정 (5/16)·2^(−13/4)'], [0.1314, 0.03285],
    source='revision_summary_r5_1_micpro_20270102.md §0 · §1 N1-곡률', colors=['#dc2626', '#16a34a'], labw=230))

# ---------------- r4 MICPRO ----------------
out('r4_hybrid.svg', grouped_hbars('모드 게이트 하이브리드: suite별 후회 (% of oracle)', ['burst20', 'drift20', 'lorawan50', 'esp32'],
    {'UATimer core 80 B': [22.34, 346.94, 3.10, 0.29], 'Window W=16 32 B': [20.89, 18.64, 8.45, 20.45], 'UATimer+SW 112 B': [20.89, 18.64, 3.10, 0.29]},
    source='revision_summary_r4_micpro_20270102.md §2.3 표', labw=110))
out('r4_floor_alignment.svg', diverging('Floor 정합 재생: 설정 floor → ⌈b⌉ 에너지 변화 (%)', ['web (20)', 'AR/VR (20)', 'sensing (20)', 'lorawan50 (50)', 'esp32 (1)'],
    [0.052, 0.0, 0.785, 1.503, -0.279], unit='%', legend=('감소', '증가'), source='revision_summary_r4_micpro_20270102.md §2.2 표', labw=150))
# ---------------- r3 ----------------
out('r3_public_traces.svg', grouped_hbars('공개 트레이스: oracle 대비 초과 (%, Eq. (7) 모델)', ['ESP32 24 h (284 wake)', 'LoRaWAN (43,051 간격)'],
    {'UATimer': [0.29, 3.10], 'LR 재무장': [0.01, 1.56], 'fixed-T_be / sliding': [20.45, 8.45]},
    source='revision_summary_r3_20270102.md §3 (라벨 없는 EWMA +40,777% / +128,756%는 축척상 제외)', labw=180))
out('r3_sensing.svg', S.hbars('sensing 에너지 (mJ, 낮을수록 좋음)', ['UATimer', 'LR 재무장', 'sliding / fixed-T_be', 'spin'], [4.9, 5.4, 6.0, 66.7],
    unit=' mJ', source='revision_summary_r3_20270102.md §4 (시뮬레이터 출력)', colors=['#16a34a', '#2563eb', '#2563eb', '#94a3b8'], labw=170))

# ---------------- r2 (English) ----------------
out('r2_browsing.svg', S.hbars('Browsing energy by policy, mJ (modeled; lower is better)', ['LR single-shot (old)', 'LR + T_be floor', 'LR re-arming', 'Adaptive spin-down', 'UATimer'],
    [10013.5, 4020.2, 3076.0, 2834.3, 2674.2], unit=' mJ', source='revision_summary_r2_20270102.md W3 · Table 5', colors=['#94a3b8', '#94a3b8', '#94a3b8', '#94a3b8', '#16a34a'], labw=170))
print('figures written to', HERE)
