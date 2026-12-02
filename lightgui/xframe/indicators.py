"""Technical indicators (250): per-kind compute functions.

Transpiled from the LightGUI C repo (``widgets/components/Ind*/Ind*.h``)
by ``tools/transpile_indicators.py`` -- DO NOT EDIT BY HAND; regenerate.
Each ``ind_*`` function is the C++ widget's own compute: it takes the
OHLCV bars (or the closes) plus its parameters and returns one series
per plotted line (or a result object with named line fields), with the
C++ NaN warm-up semantics (NaN until the window is full, non-finite
inputs skipped, never averaged in).

Feeding real data: ``IndicatorWidget`` (``lightgui/xframe/core.py``)
holds the series and calls :func:`compute_lines` on every draw, so a
``load_csv`` / ``set_series`` / ``add_point`` immediately recomputes the
lines from the loaded OHLCV data. With no loaded series the widget
plots the built-in deterministic demo series (``stock.demo_series``,
seed 42, 250 bars), exactly as the C++ widgets do with
``make_seeded_series(250)``.

``INDICATOR_INFO`` maps each palette kind to its compute function, the
series it consumes (``bars`` or ``closes``), its default parameters,
and which lines of the result it plots.
"""

import math
from types import SimpleNamespace

from lightgui.xframe.stock import demo_series


def _fmax(a, b):
    """``std::max`` on doubles: NaN is ignored (the other operand wins)."""
    if isinstance(a, float) and math.isnan(a):
        return b
    if isinstance(b, float) and math.isnan(b):
        return a
    return a if a > b else b


def _fmin(a, b):
    """``std::min`` on doubles: NaN is ignored (the other operand wins)."""
    if isinstance(a, float) and math.isnan(a):
        return b
    if isinstance(b, float) and math.isnan(b):
        return a
    return a if a < b else b


def _closes(bars):
    return [b[3] for b in bars]


def _opens(bars):
    return [b[0] for b in bars]


def _highs(bars):
    return [b[1] for b in bars]


def _lows(bars):
    return [b[2] for b in bars]


def _volumes(bars):
    return [b[4] for b in bars]


def _typical(bars):
    return [(b[1] + b[2] + b[3]) / 3.0 for b in bars]


# --- shared helpers (deduped by body hash) ---
# C++ provenance: lightgui 9088092

def adx_v(s, p):
    dx = list(dx_v(s, p))
    o = [float("nan")] * (len(s))
    if (p < 1):
        p = 1
    ssum = 0.0
    cnt = 0
    for i in range(0, len(s)):
            if (not math.isfinite(dx[i])):
                continue
            cnt += 1
            ssum += dx[i]
            if (cnt == p):
                o[i] = (ssum / p)
            elif (cnt > p):
                o[i] = (o[(i - 1)] + ((dx[i] - o[(i - 1)]) / p))
    return o

def atr(s, p):
    return ema_wilder(tr(s), p)

def atr_v(s, p):
    tr = list(tr_v(s))
    o = [float("nan")] * (len(s))
    if (p < 1):
        p = 1
    acc = 0.0
    for i in range(0, len(s)):
            acc += tr[i]
            if ((i + 1) == int(p)):
                o[i] = (acc / p)
            elif ((i + 1) > int(p)):
                o[i] = (o[(i - 1)] + ((tr[i] - o[(i - 1)]) / p))
    return o

def di_minus_v(s, p):
    o = [float("nan")] * (len(s))
    if (p < 1):
        p = 1
    sp = 0.0
    sm = 0.0
    st = 0.0
    for i in range(0, len(s)):
            pdm = 0.0
            mdm = 0.0
            tr = 0.0
            pdm, mdm, tr = dm_tr(s, i)
            sp += pdm
            sm += mdm
            st += tr
            if ((i + 1) == int(p)):
                    o[i] = (((100.0 * (sm / p)) / (st / p)) if (st > 0.0) else 0.0)
            elif ((i + 1) > int(p)):
                    sp = ((sp - (sp / p)) + pdm)
                    sm = ((sm - (sm / p)) + mdm)
                    st = ((st - (st / p)) + tr)
                    o[i] = (((100.0 * sm) / st) if (st > 0.0) else 0.0)
    return o

def di_plus_v(s, p):
    o = [float("nan")] * (len(s))
    if (p < 1):
        p = 1
    sp = 0.0
    sm = 0.0
    st = 0.0
    for i in range(0, len(s)):
            pdm = 0.0
            mdm = 0.0
            tr = 0.0
            pdm, mdm, tr = dm_tr(s, i)
            sp += pdm
            sm += mdm
            st += tr
            if ((i + 1) == int(p)):
                    o[i] = (((100.0 * (sp / p)) / (st / p)) if (st > 0.0) else 0.0)
            elif ((i + 1) > int(p)):
                    sp = ((sp - (sp / p)) + pdm)
                    sm = ((sm - (sm / p)) + mdm)
                    st = ((st - (st / p)) + tr)
                    o[i] = (((100.0 * sp) / st) if (st > 0.0) else 0.0)
    return o

def dm_tr(s, i):
    pdm = 0.0
    mdm = 0.0
    tr = 0.0
    if (i == 0):
            tr = (s[0][1] - s[0][2])
            return (pdm, mdm, tr)
    up = (s[i][1] - s[(i - 1)][1])
    dn = (s[(i - 1)][2] - s[i][2])
    if ((up > dn) and (up > 0.0)):
        pdm = up
    if ((dn > up) and (dn > 0.0)):
        mdm = dn
    a = (s[i][1] - s[i][2])
    b = abs((s[i][1] - s[(i - 1)][3]))
    c = abs((s[i][2] - s[(i - 1)][3]))
    tr = max(a, max(b, c))
    return (pdm, mdm, tr)

def dx_v(s, p):
    plus = list(di_plus_v(s, p))
    minus = list(di_minus_v(s, p))
    o = [float("nan")] * (len(s))
    for i in range(0, len(s)):
            if ((not math.isfinite(plus[i])) or (not math.isfinite(minus[i]))):
                continue
            sum_ = (plus[i] + minus[i])
            o[i] = (((100.0 * abs((plus[i] - minus[i]))) / sum_) if (sum_ > 0.0) else 0.0)
    return o

def ema_239a7b94(v, p):
    o = [float("nan")] * (len(v))
    if (not v):
        return o
    k = (2.0 / (p + 1))
    e = v[0]
    for i in range(0, len(v)):
            e = (v[0] if (i == 0) else (e + (k * (v[i] - e))))
            if (i >= int((p - 1))):
                o[i] = e
    return o

def ema_51fe74d0(v, p):
    o = [float("nan")] * (len(v))
    if (p <= 0):
        return o
    if (p == 1):
        return v
    a = (2.0 / (p + 1.0))
    prev = 0.0
    have = False
    run = 0
    s = 0.0
    for i in range(0, len(v)):
            if (not math.isfinite(v[i])):
                    run = 0
                    s = 0.0
                    have = False
                    continue
            s += v[i]
            run += 1
            if ((not have) and (run >= p)):
                    prev = (s / p)
                    o[i] = prev
                    have = True
            elif have:
                    prev = ((a * v[i]) + ((1.0 - a) * prev))
                    o[i] = prev
    return o

def ema_v(x, p):
    o = [float("nan")] * (len(x))
    if (p < 1):
        p = 1
    if (not x):
        return o
    k = (2.0 / (p + 1.0))
    cnt = 0
    s = 0.0
    prev = float("nan")
    for i in range(0, len(x)):
            if (not math.isfinite(x[i])):
                continue
            if (not math.isfinite(prev)):
                    s += x[i]
                    cnt += 1
                    if (cnt == p):
                            prev = (s / p)
                            o[i] = prev
            else:
                    prev = ((x[i] * k) + (prev * (1.0 - k)))
                    o[i] = prev
    return o

def ema_wilder(v, p):
    o = [float("nan")] * (len(v))
    if (not v):
        return o
    s = 0.0
    e = 0.0
    for i in range(0, len(v)):
            s += v[i]
            if (i == int((p - 1))):
                e = (s / p)
            elif (i >= int(p)):
                e = (e + ((v[i] - e) / p))
            if (i >= int((p - 1))):
                o[i] = e
    return o

def fin(v):
    return math.isfinite(v)

def fin_v(v):
    return math.isfinite(v)

def hh(v, p):
    o = [float("nan")] * (len(v))
    for i in range(0, len(v)):
            if (i < int((p - 1))):
                continue
            m = v[i]
            for k in range(1, p):
                m = max(m, v[(i - int(k))])
            o[i] = m
    return o

def highest(v, i, p):
    m = (-1e300)
    for k in range(0, min(p, (i + 1))):
        m = max(m, v[(i - int(k))])
    return m

def highest_v(x, i, p):
    m = (-1e300)
    lo = (((i + 1) - int(p)) if ((i + 1) >= int(p)) else 0)
    for j in range(lo, (i + 1)):
        m = max(m, x[j])
    return m

def linreg_parts(x, i, p):
    slope = 0.0
    icept = 0.0
    value = 0.0
    rsq = float("nan")
    if ((p < 2) or ((i + 1) < int(p))):
        return (slope, icept, value, rsq)
    sx = 0.0
    sy = 0.0
    sxx = 0.0
    sxy = 0.0
    for j in range(0, p):
            xv = float(j)
            yv = x[((i - int((p - 1))) + int(j))]
            sx += xv
            sy += yv
            sxx += (xv * xv)
            sxy += (xv * yv)
    den = ((float(p) * sxx) - (sx * sx))
    if (den == 0.0):
        return (slope, icept, value, rsq)
    slope = (((float(p) * sxy) - (sx * sy)) / den)
    icept = ((sy - (slope * sx)) / p)
    value = (icept + (slope * (p - 1)))
    ymean = (sy / p)
    sst = 0.0
    sse = 0.0
    for j in range(0, p):
            yv = x[((i - int((p - 1))) + int(j))]
            fit = (icept + (slope * j))
            sst += ((yv - ymean) * (yv - ymean))
            sse += ((yv - fit) * (yv - fit))
    rsq = ((1.0 - (sse / sst)) if (sst > 0.0) else 1.0)
    return (slope, icept, value, rsq)

def linreg_r2_at(v, i, p):
    mean = 0
    for k in range(0, p):
        mean += v[((i - int((p - 1))) + int(k))]
    mean /= p
    ss_tot = 0
    ss_res = 0
    slope = linreg_slope_at(v, i, p)
    inter = (mean - ((slope * (p - 1)) / 2.0))
    for k in range(0, p):
            y = v[((i - int((p - 1))) + int(k))]
            fit = (inter + (slope * k))
            ss_tot += ((y - mean) * (y - mean))
            ss_res += ((y - fit) * (y - fit))
    return (0.0 if (ss_tot == 0.0) else (1.0 - (ss_res / ss_tot)))

def linreg_slope_at(v, i, p):
    sx = 0
    sy = 0
    sxx = 0
    sxy = 0
    for k in range(0, p):
            x = float(k)
            y = v[((i - int((p - 1))) + int(k))]
            sx += x
            sy += y
            sxx += (x * x)
            sxy += (x * y)
    den = ((float(p) * sxx) - (sx * sx))
    return (0.0 if (den == 0.0) else (((float(p) * sxy) - (sx * sy)) / den))

def linreg_value_at(v, i, p):
    sx = 0
    sy = 0
    sxx = 0
    sxy = 0
    for k in range(0, p):
            x = float(k)
            y = v[((i - int((p - 1))) + int(k))]
            sx += x
            sy += y
            sxx += (x * x)
            sxy += (x * y)
    den = ((float(p) * sxx) - (sx * sx))
    if (den == 0.0):
        return (sy / p)
    slope = (((float(p) * sxy) - (sx * sy)) / den)
    inter = ((sy - (slope * sx)) / p)
    return (inter + (slope * (p - 1)))

def ll(v, p):
    o = [float("nan")] * (len(v))
    for i in range(0, len(v)):
            if (i < int((p - 1))):
                continue
            m = v[i]
            for k in range(1, p):
                m = min(m, v[(i - int(k))])
            o[i] = m
    return o

def logret(c):
    o = [0.0] * (len(c))
    for i in range(1, len(c)):
        if ((c[i] > 0) and (c[(i - 1)] > 0)):
            o[i] = math.log((c[i] / c[(i - 1)]))
    return o

def lowest(v, i, p):
    m = 1e300
    for k in range(0, min(p, (i + 1))):
        m = min(m, v[(i - int(k))])
    return m

def lowest_v(x, i, p):
    m = 1e300
    lo = (((i + 1) - int(p)) if ((i + 1) >= int(p)) else 0)
    for j in range(lo, (i + 1)):
        m = min(m, x[j])
    return m

def mid_v(hi, lo, p):
    o = [float("nan")] * (len(hi))
    for i in range(0, len(hi)):
        if ((i + 1) >= int(p)):
            o[i] = ((highest_v(hi, i, p) + lowest_v(lo, i, p)) / 2.0)
    return o

def nan_v():
    return float("nan")

def nanv():
    return float("nan")

def rsi_series(c, p):
    n = len(c)
    o = [float("nan")] * (n)
    if ((n < int((p + 1))) or (p <= 0)):
        return o
    g = [0.0] * (n)
    l = [0.0] * (n)
    for i in range(1, n):
            d = (c[i] - c[(i - 1)])
            g[i] = (d if (d > 0) else 0.0)
            l[i] = ((-d) if (d < 0) else 0.0)
    ag = list(wilder(g, p))
    al = list(wilder(l, p))
    for i in range(0, n):
            if ((not math.isfinite(ag[i])) or (not math.isfinite(al[i]))):
                continue
            den = (ag[i] + al[i])
            o[i] = (50.0 if (den == 0.0) else ((100.0 * ag[i]) / den))
    return o

def sma_30e386ad(v, p):
    o = [float("nan")] * (len(v))
    if (p <= 0):
        return o
    if (p == 1):
        return v
    for i in range(0, len(v)):
            if (i < int((p - 1))):
                continue
            s = 0.0
            ok = True
            for k in range(0, p):
                    if (not math.isfinite(v[(i - int(k))])):
                        ok = False
                    else:
                        s += v[(i - int(k))]
            if ok:
                o[i] = (s / p)
    return o

def sma_58520e20(v, p):
    o = [float("nan")] * (len(v))
    if (p <= 1):
        return v
    s = 0.0
    for i in range(0, len(v)):
            s += v[i]
            if (i >= int(p)):
                s -= v[(i - int(p))]
            if (i >= int((p - 1))):
                o[i] = (s / p)
    return o

def sma_v(x, p):
    o = [float("nan")] * (len(x))
    if (p < 1):
        p = 1
    for i in range(0, len(x)):
            if ((i + 1) < int(p)):
                continue
            s = 0.0
            ok = True
            for j in range(0, p):
                    v = x[(i - int(j))]
                    if (not math.isfinite(v)):
                            ok = False
                            break
                    s += v
            if ok:
                o[i] = (s / p)
    return o

def smma_v(x, p):
    o = [float("nan")] * (len(x))
    if (p < 1):
        p = 1
    if (not x):
        return o
    cnt = 0
    s = 0.0
    prev = float("nan")
    for i in range(0, len(x)):
            if (not math.isfinite(x[i])):
                continue
            if (not math.isfinite(prev)):
                    s += x[i]
                    cnt += 1
                    if (cnt == p):
                            prev = (s / p)
                            o[i] = prev
            else:
                    prev = (prev + ((x[i] - prev) / p))
                    o[i] = prev
    return o

def stddev_7bc07ae7(v, p):
    o = [float("nan")] * (len(v))
    m = list(sma_58520e20(v, p))
    sq = [0.0] * (len(v))
    for i in range(0, len(v)):
        sq[i] = (v[i] * v[i])
    ms = list(sma_58520e20(sq, p))
    for i in range(0, len(v)):
        if math.isfinite(m[i]):
                var = (ms[i] - (m[i] * m[i]))
                o[i] = math.sqrt((var if (var > 0) else 0.0))
    return o

def stddev_8463129b(v, p):
    o = [float("nan")] * (len(v))
    if (p <= 1):
        return o
    m = list(sma_30e386ad(v, p))
    for i in range(0, len(v)):
            if (not math.isfinite(m[i])):
                continue
            ok = True
            for k in range(0, p):
                if (not math.isfinite(v[(i - int(k))])):
                    ok = False
            if (not ok):
                continue
            s = 0.0
            for k in range(0, p):
                    d = (v[(i - int(k))] - m[i])
                    s += (d * d)
            o[i] = math.sqrt((s / p))
    return o

def stoch_k(h, l, c, p):
    o = [float("nan")] * (len(c))
    for i in range(0, len(c)):
            if (i < int((p - 1))):
                continue
            hh = highest(h, i, p)
            ll = lowest(l, i, p)
            if (hh == ll):
                    o[i] = 50.0
                    continue
            o[i] = ((100.0 * (c[i] - ll)) / (hh - ll))
    return o

def super_smoother(v, p):
    o = [float("nan")] * (len(v))
    if (p < 2):
        return v
    pi = 3.141592653589793
    a1 = math.exp((((-1.414) * pi) / p))
    b1 = ((2.0 * a1) * math.cos(((1.414 * pi) / p)))
    c2 = b1
    c3 = ((-a1) * a1)
    c1 = ((1.0 - c2) - c3)
    for i in range(0, len(v)):
            if (not math.isfinite(v[i])):
                continue
            pm1 = (v[(i - 1)] if ((i >= 1) and math.isfinite(v[(i - 1)])) else v[i])
            o1 = (o[(i - 1)] if ((i >= 1) and math.isfinite(o[(i - 1)])) else 0.0)
            o2 = (o[(i - 2)] if ((i >= 2) and math.isfinite(o[(i - 2)])) else 0.0)
            if (i < 2):
                    o[i] = v[i]
                    continue
            o[i] = ((((c1 * (v[i] + pm1)) / 2.0) + (c2 * o1)) + (c3 * o2))
    return o

def tr(s):
    o = [float("nan")] * (len(s))
    for i in range(0, len(s)):
            if (i == 0):
                o[i] = (s[i][1] - s[i][2])
            else:
                o[i] = max([(s[i][1] - s[i][2]), abs((s[i][1] - s[(i - 1)][3])), abs((s[i][2] - s[(i - 1)][3]))])
    return o

def tr_v(s):
    o = [0.0] * (len(s))
    for i in range(0, len(s)):
            if (i == 0):
                    o[i] = (s[i][1] - s[i][2])
                    continue
            a = (s[i][1] - s[i][2])
            b = abs((s[i][1] - s[(i - 1)][3]))
            c = abs((s[i][2] - s[(i - 1)][3]))
            o[i] = max(a, max(b, c))
    return o

def wilder(v, p):
    o = [float("nan")] * (len(v))
    if (p <= 0):
        return o
    a = (1.0 / p)
    prev = 0.0
    have = False
    run = 0
    s = 0.0
    for i in range(0, len(v)):
            if (not math.isfinite(v[i])):
                    run = 0
                    s = 0.0
                    have = False
                    continue
            s += v[i]
            run += 1
            if ((not have) and (run >= p)):
                    prev = (s / p)
                    o[i] = prev
                    have = True
            elif have:
                    prev = ((a * v[i]) + ((1.0 - a) * prev))
                    o[i] = prev
    return o

def wma_v(x, p):
    o = [float("nan")] * (len(x))
    if (p < 1):
        p = 1
    wsum = ((float(p) * (p + 1)) / 2.0)
    for i in range(0, len(x)):
            if ((i + 1) < int(p)):
                continue
            s = 0.0
            ok = True
            for j in range(0, p):
                    v = x[(i - int(j))]
                    if (not math.isfinite(v)):
                            ok = False
                            break
                    s += (v * (p - j))
            if ok:
                o[i] = (s / wsum)
    return o

# --- per-kind compute functions ---

def ind_adx(series, period):
    return adx_v(series, period)

def ind_adxr(series, period):
    a = list(adx_v(series, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if ((math.isfinite(a[i]) and (i >= int(period))) and math.isfinite(a[(i - int(period))])):
            o[i] = ((a[i] + a[(i - int(period))]) / 2.0)
    return o

def ind_alma(closes, period, offset, sigma):
    o = [float("nan")] * (len(closes))
    if (period < 1):
        period = 1
    m = (offset * (period - 1))
    w = [0.0] * (int(period))
    ws = 0.0
    for i in range(0, period):
            w[int(i)] = math.exp(((-((i - m) * (i - m))) / ((2.0 * sigma) * sigma)))
            ws += w[int(i)]
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            s = 0.0
            for j in range(0, period):
                s += (closes[((i - int((period - 1))) + int(j))] * w[int(j)])
            o[i] = (s / ws)
    return o

def ind_apo(closes, fast=12, slow=26):
    ef = list(ema_51fe74d0(closes, fast))
    es = list(ema_51fe74d0(closes, slow))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(ef[i]) and math.isfinite(es[i])):
            out[i] = (ef[i] - es[i])
    return out

def ind_atr(series, period=14):
    return atr(series, period)

def ind_accelerator_oscillator(s, fast=5, slow=34, smooth=5):
    h = list(_highs(s))
    l = list(_lows(s))
    med = [float("nan")] * (len(h))
    for i in range(0, len(h)):
        med[i] = ((h[i] + l[i]) / 2.0)
    f = list(sma_30e386ad(med, fast))
    sl = list(sma_30e386ad(med, slow))
    ao = [float("nan")] * (len(med))
    for i in range(0, len(med)):
        if (math.isfinite(f[i]) and math.isfinite(sl[i])):
            ao[i] = (f[i] - sl[i])
    sm = list(sma_30e386ad(ao, smooth))
    out = [float("nan")] * (len(med))
    for i in range(0, len(med)):
        if (math.isfinite(ao[i]) and math.isfinite(sm[i])):
            out[i] = (ao[i] - sm[i])
    return out

def ind_accumulation_distribution_line(series, period=1):
    o = [float("nan")] * (len(series))
    acc = 0.0
    for i in range(0, len(series)):
            range_ = (series[i][1] - series[i][2])
            clv = ((((series[i][3] - series[i][2]) - (series[i][1] - series[i][3])) / range_) if (range_ != 0.0) else 0.0)
            acc += (clv * series[i][4])
            o[i] = acc
    return o

def ind_accumulative_swing_index(series, limitMove):
    o = [float("nan")] * (len(series))
    if (limitMove <= 0.0):
        limitMove = 1.0
    acc = 0.0
    for i in range(1, len(series)):
            b = series[i]
            p = series[(i - 1)]
            rnum = abs((b[1] - p[3]))
            rden = abs((b[2] - p[3]))
            r = max(rnum, max(rden, (b[1] - b[2])))
            k = max(rnum, rden)
            num = (((b[3] - p[3]) + (0.5 * (b[3] - b[0]))) + (0.25 * (p[3] - p[0])))
            si = ((((50.0 * num) / r) * (k / limitMove)) if (r > 0.0) else 0.0)
            acc += si
            o[i] = acc
    return o

def ind_adaptive_cyber_cycle(closes, dummy=0):
    n = len(closes)
    out = [float("nan")] * (n)
    sm = [0.0] * (n)
    cy = [0.0] * (n)
    cyc = [0.0] * (n)
    for i in range(0, n):
            c0 = closes[i]
            c1 = (closes[(i - 1)] if (i >= 1) else c0)
            c2 = (closes[(i - 2)] if (i >= 2) else c0)
            c3 = (closes[(i - 3)] if (i >= 3) else c0)
            sm[i] = ((((c0 + (2.0 * c1)) + (2.0 * c2)) + c3) / 6.0)
    for i in range(0, n):
            a = 0.07
            if (i >= 50):
                    cross = 0
                    for k in range((i - 49), i):
                        if ((cyc[k] >= 0.0) != (cyc[(k - 1)] >= 0.0)):
                            cross += 1
                    p = (20.0 if (cross == 0) else (98.0 / cross))
                    if (p < 10.0):
                        p = 10.0
                    if (p > 40.0):
                        p = 40.0
                    a = ((0.07 * 20.0) / p)
                    if (a < 0.02):
                        a = 0.02
                    if (a > 0.20):
                        a = 0.20
            s1 = (sm[(i - 1)] if (i >= 1) else sm[i])
            s2 = (sm[(i - 2)] if (i >= 2) else sm[i])
            y1 = (cy[(i - 1)] if (i >= 1) else 0.0)
            y2 = (cy[(i - 2)] if (i >= 2) else 0.0)
            cy[i] = (((((1.0 - (a / 2.0)) * (1.0 - (a / 2.0))) * ((sm[i] - (2.0 * s1)) + s2)) + ((2.0 * (1.0 - a)) * y1)) - (((1.0 - a) * (1.0 - a)) * y2))
            cyc[i] = cy[i]
            if (i >= 7):
                out[i] = cy[i]
    return out

def ind_adaptive_rsi(closes, period=14):
    n = len(closes)
    out = [float("nan")] * (n)
    if (n < 12):
        return out
    ag = 0.0
    al = 0.0
    have = False
    for i in range(1, n):
            d = (closes[i] - closes[(i - 1)])
            g = (d if (d > 0) else 0.0)
            l = ((-d) if (d < 0) else 0.0)
            eff = 0.0
            if (i >= 10):
                    dir = abs((closes[i] - closes[(i - 10)]))
                    vol = 0.0
                    for k in range((i - 9), (i + 1)):
                        vol += abs((closes[k] - closes[(k - 1)]))
                    eff = (0.0 if (vol == 0.0) else (dir / vol))
            p = int(round((5.0 + ((1.0 - eff) * 25.0))))
            if (p < 5):
                p = 5
            if (p > 30):
                p = 30
            a = (1.0 / p)
            if (not have):
                    if (i >= int(period)):
                            sg = 0.0
                            sl = 0.0
                            for k in range(((i - int(period)) + 1), (i + 1)):
                                    dd = (closes[k] - closes[(k - 1)])
                                    sg += (dd if (dd > 0) else 0.0)
                                    sl += ((-dd) if (dd < 0) else 0.0)
                            ag = (sg / period)
                            al = (sl / period)
                            have = True
                    else:
                        continue
            else:
                    ag = ((a * g) + ((1.0 - a) * ag))
                    al = ((a * l) + ((1.0 - a) * al))
            den = (ag + al)
            out[i] = (50.0 if (den == 0.0) else ((100.0 * ag) / den))
    return out

def ind_alligator_jaw(closes, period, shift):
    s = list(smma_v(closes, period))
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if ((i >= int(shift)) and math.isfinite(s[(i - int(shift))])):
            o[i] = s[(i - int(shift))]
    return o

def ind_alligator_lips(closes, period, shift):
    s = list(smma_v(closes, period))
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if ((i >= int(shift)) and math.isfinite(s[(i - int(shift))])):
            o[i] = s[(i - int(shift))]
    return o

def ind_alligator_teeth(closes, period, shift):
    s = list(smma_v(closes, period))
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if ((i >= int(shift)) and math.isfinite(s[(i - int(shift))])):
            o[i] = s[(i - int(shift))]
    return o

def ind_anchored_vwap(series, period=50):
    tp = list(_typical(series))
    o = [float("nan")] * (len(series))
    anchor = int(max(0, (period - 1)))
    if (anchor >= len(series)):
        anchor = ((len(series) - 1) if (len(series) > 0) else 0)
    pv = 0.0
    vv = 0.0
    for i in range(anchor, len(series)):
            pv += (tp[i] * series[i][4])
            vv += series[i][4]
            if (vv != 0.0):
                o[i] = (pv / vv)
    return o

def ind_aroon_down(series, period):
    o = [float("nan")] * (len(series))
    lo = list(_lows(series))
    for i in range(0, len(series)):
            if ((i + 1) < int(period)):
                continue
            since = 0
            m = 1e300
            for j in range(0, period):
                if (lo[(i - int(j))] <= m):
                        m = lo[(i - int(j))]
                        since = j
            o[i] = ((100.0 * (period - since)) / period)
    return o

def ind_aroon_osc(series, period):
    o = [float("nan")] * (len(series))
    hi = list(_highs(series))
    lo = list(_lows(series))
    for i in range(0, len(series)):
            if ((i + 1) < int(period)):
                continue
            su = 0
            sd = 0
            m = (-1e300)
            for j in range(0, period):
                if (hi[(i - int(j))] >= m):
                        m = hi[(i - int(j))]
                        su = j
            m = 1e300
            for j in range(0, period):
                if (lo[(i - int(j))] <= m):
                        m = lo[(i - int(j))]
                        sd = j
            o[i] = ((100.0 * (sd - su)) / period)
    return o

def ind_aroon_up(series, period):
    o = [float("nan")] * (len(series))
    hi = list(_highs(series))
    for i in range(0, len(series)):
            if ((i + 1) < int(period)):
                continue
            since = 0
            m = (-1e300)
            for j in range(0, period):
                if (hi[(i - int(j))] >= m):
                        m = hi[(i - int(j))]
                        since = j
            o[i] = ((100.0 * (period - since)) / period)
    return o

def ind_autocorrelation(series, period=20):
    lr = list(logret(_closes(series)))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int(period)):
                continue
            mean = 0.0
            n = 0
            for j in range(0, period):
                if math.isfinite(lr[(i - int(j))]):
                        mean += lr[(i - int(j))]
                        n += 1
            if (n < period):
                continue
            mean /= n
            num = 0.0
            den = 0.0
            for j in range(0, period):
                    d = (lr[(i - int(j))] - mean)
                    den += (d * d)
            for j in range(1, period):
                num += ((lr[(i - int(j))] - mean) * (lr[((i - int(j)) - 1)] - mean))
            o[i] = ((num / den) if (den != 0.0) else 0.0)
    return o

def ind_awesome_oscillator(s, fast=5, slow=34):
    h = list(_highs(s))
    l = list(_lows(s))
    med = [float("nan")] * (len(h))
    for i in range(0, len(h)):
        med[i] = ((h[i] + l[i]) / 2.0)
    f = list(sma_30e386ad(med, fast))
    sl = list(sma_30e386ad(med, slow))
    out = [float("nan")] * (len(med))
    for i in range(0, len(med)):
        if (math.isfinite(f[i]) and math.isfinite(sl[i])):
            out[i] = (f[i] - sl[i])
    return out

def ind_balance_of_power(s, period=14):
    o = list(_opens(s))
    c = list(_closes(s))
    h = list(_highs(s))
    l = list(_lows(s))
    bop = [float("nan")] * (len(c))
    for i in range(0, len(c)):
        bop[i] = (0.0 if (h[i] == l[i]) else ((c[i] - o[i]) / (h[i] - l[i])))
    return sma_30e386ad(bop, period)

def ind_bear_power(s, period=13):
    l = list(_lows(s))
    c = list(_closes(s))
    e = list(ema_51fe74d0(c, period))
    out = [float("nan")] * (len(c))
    for i in range(0, len(c)):
        if math.isfinite(e[i]):
            out[i] = (l[i] - e[i])
    return out

def ind_bollinger_bands(series, period=20, mult=2.0):
    c = list(_closes(series))
    m = list(sma_58520e20(c, period))
    sd = list(stddev_7bc07ae7(c, period))
    r = SimpleNamespace(upper=[], middle=[], lower=[])
    r.upper = [float("nan")] * (len(series))
    r.middle = list(m)
    r.lower = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if math.isfinite(m[i]):
                r.upper[i] = (m[i] + (mult * sd[i]))
                r.lower[i] = (m[i] - (mult * sd[i]))
    return r

def ind_bollinger_bandwidth(series, period=20, mult=2.0):
    c = list(_closes(series))
    m = list(sma_58520e20(c, period))
    sd = list(stddev_7bc07ae7(c, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if (math.isfinite(m[i]) and (m[i] != 0.0)):
            o[i] = (((2.0 * mult) * sd[i]) / m[i])
    return o

def ind_bollinger_percent_b(series, period=20, mult=2.0):
    c = list(_closes(series))
    m = list(sma_58520e20(c, period))
    sd = list(stddev_7bc07ae7(c, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if math.isfinite(m[i]):
                up = (m[i] + (mult * sd[i]))
                lo = (m[i] - (mult * sd[i]))
                if (up != lo):
                    o[i] = ((series[i][3] - lo) / (up - lo))
    return o

def ind_bull_power(s, period=13):
    h = list(_highs(s))
    c = list(_closes(s))
    e = list(ema_51fe74d0(c, period))
    out = [float("nan")] * (len(c))
    for i in range(0, len(c)):
        if math.isfinite(e[i]):
            out[i] = (h[i] - e[i])
    return out

def ind_cci(s, period=20):
    tp = list(_typical(s))
    m = list(sma_30e386ad(tp, period))
    out = [float("nan")] * (len(tp))
    for i in range(0, len(tp)):
            if (not math.isfinite(m[i])):
                continue
            ok = True
            for k in range(0, period):
                if (not math.isfinite(tp[(i - int(k))])):
                    ok = False
            if (not ok):
                continue
            md = 0.0
            for k in range(0, period):
                md += abs((tp[(i - int(k))] - m[i]))
            md /= period
            out[i] = (0.0 if (md == 0.0) else ((tp[i] - m[i]) / (0.015 * md)))
    return out

def ind_camarilla_pivot_points(series, period=1):
    r = SimpleNamespace(pivot=[], r1=[], s1=[])
    r.pivot = [float("nan")] * (len(series))
    r.r1 = [float("nan")] * (len(series))
    r.s1 = [float("nan")] * (len(series))
    for i in range(1, len(series)):
            range_ = (series[(i - 1)][1] - series[(i - 1)][2])
            p = (((series[(i - 1)][1] + series[(i - 1)][2]) + series[(i - 1)][3]) / 3.0)
            r.pivot[i] = p
            r.r1[i] = (series[(i - 1)][3] + ((range_ * 1.1) / 12.0))
            r.s1[i] = (series[(i - 1)][3] - ((range_ * 1.1) / 12.0))
    return r

def ind_center_of_gravity(closes, period=10):
    n = len(closes)
    out = [float("nan")] * (n)
    for i in range(int((period - 1)), n):
            num = 0.0
            den = 0.0
            for k in range(0, period):
                    w = float((k + 1))
                    num += (w * closes[(i - int(k))])
                    den += closes[(i - int(k))]
            out[i] = (0.0 if (den == 0.0) else ((-num) / den))
    return out

def ind_chaikin_money_flow(series, period=20):
    mf = [0.0] * (len(series))
    vol = [0.0] * (len(series))
    for i in range(0, len(series)):
            range_ = (series[i][1] - series[i][2])
            clv = ((((series[i][3] - series[i][2]) - (series[i][1] - series[i][3])) / range_) if (range_ != 0.0) else 0.0)
            mf[i] = (clv * series[i][4])
            vol[i] = series[i][4]
    sm = list(sma_58520e20(mf, period))
    sv = list(sma_58520e20(vol, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if (math.isfinite(sm[i]) and (sv[i] != 0.0)):
            o[i] = (sm[i] / sv[i])
    return o

def ind_chaikin_oscillator(series, period=14):
    adl = [0.0] * (len(series))
    acc = 0.0
    for i in range(0, len(series)):
            range_ = (series[i][1] - series[i][2])
            clv = ((((series[i][3] - series[i][2]) - (series[i][1] - series[i][3])) / range_) if (range_ != 0.0) else 0.0)
            acc += (clv * series[i][4])
            adl[i] = acc
    fast = list(ema_239a7b94(adl, 3))
    slow = list(ema_239a7b94(adl, 10))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if (math.isfinite(fast[i]) and math.isfinite(slow[i])):
            o[i] = (fast[i] - slow[i])
    return o

def ind_chaikin_volatility(series, period=10):
    hl = [0.0] * (len(series))
    for i in range(0, len(series)):
        hl[i] = (series[i][1] - series[i][2])
    e = list(ema_239a7b94(hl, period))
    o = [float("nan")] * (len(series))
    for i in range(int(period), len(series)):
        if ((math.isfinite(e[i]) and math.isfinite(e[(i - int(period))])) and (e[(i - int(period))] != 0.0)):
            o[i] = ((100.0 * (e[i] - e[(i - int(period))])) / e[(i - int(period))])
    return o

def ind_chande_forecast_oscillator(closes, period=5):
    out = [float("nan")] * (len(closes))
    for i in range(int((period - 1)), len(closes)):
            if (closes[i] == 0.0):
                continue
            out[i] = ((100.0 * (closes[i] - linreg_value_at(closes, i, period))) / closes[i])
    return out

def ind_chande_kroll_stop(series, period, mult):
    atr = list(atr_v(series, period))
    o = [float("nan")] * (len(series))
    hi = list(_highs(series))
    for i in range(0, len(series)):
        if (((i + 1) >= int(period)) and math.isfinite(atr[i])):
            o[i] = (highest_v(hi, i, period) - (mult * atr[i]))
    return o

def ind_chande_momentum_oscillator(closes, period=20):
    n = len(closes)
    out = [float("nan")] * (n)
    for i in range(int(period), n):
            up = 0.0
            dn = 0.0
            for k in range(((i - int(period)) + 1), (i + 1)):
                    d = (closes[k] - closes[(k - 1)])
                    if (d > 0):
                        up += d
                    else:
                        dn -= d
            out[i] = (0.0 if ((up + dn) == 0.0) else ((100.0 * (up - dn)) / (up + dn)))
    return out

def ind_chandelier_exit(series, period=22, mult=3.0):
    h = list(_highs(series))
    l = list(_lows(series))
    a = list(atr(series, period))
    r = SimpleNamespace(long_exit=[], short_exit=[])
    r.long_exit = list(hh(h, period))
    r.short_exit = list(ll(l, period))
    for i in range(0, len(series)):
            if (math.isfinite(r.long_exit[i]) and math.isfinite(a[i])):
                r.long_exit[i] = (r.long_exit[i] - (mult * a[i]))
            if (math.isfinite(r.short_exit[i]) and math.isfinite(a[i])):
                r.short_exit[i] = (r.short_exit[i] + (mult * a[i]))
    return r

def ind_chandelier_long(series, period, mult):
    atr = list(atr_v(series, period))
    o = [float("nan")] * (len(series))
    hi = list(_highs(series))
    for i in range(0, len(series)):
        if (((i + 1) >= int(period)) and math.isfinite(atr[i])):
            o[i] = (highest_v(hi, i, period) - (mult * atr[i]))
    return o

def ind_chandelier_short(series, period, mult):
    atr = list(atr_v(series, period))
    o = [float("nan")] * (len(series))
    lo = list(_lows(series))
    for i in range(0, len(series)):
        if (((i + 1) >= int(period)) and math.isfinite(atr[i])):
            o[i] = (lowest_v(lo, i, period) + (mult * atr[i]))
    return o

def ind_chikou_span(closes, period):
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if ((i + int(period)) < len(closes)):
            o[i] = closes[(i + int(period))]
    return o

def ind_choppiness_index(s, period=14):
    n = len(s)
    out = [float("nan")] * (n)
    for i in range(int((period - 1)), n):
            tr = 0.0
            hh = (-1e300)
            ll = 1e300
            for k in range(0, period):
                    j = (i - int(k))
                    h = s[j][1]
                    l = s[j][2]
                    t = (h - l)
                    if (j > 0):
                            t = max(t, abs((h - s[(j - 1)][3])))
                            t = max(t, abs((l - s[(j - 1)][3])))
                    tr += t
                    hh = max(hh, h)
                    ll = min(ll, l)
            range_ = (hh - ll)
            if ((range_ <= 0.0) or (tr <= 0.0)):
                continue
            out[i] = ((100.0 * math.log10((tr / range_))) / math.log10(float(period)))
    return out

def ind_close_volatility(series, period=20):
    lr = list(logret(_closes(series)))
    sd = list(stddev_7bc07ae7(lr, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if math.isfinite(sd[i]):
            o[i] = (100.0 * sd[i])
    return o

def ind_connors_rsi(s, period=3):
    n = len(s)
    out = [float("nan")] * (n)
    closes = list(_closes(s))
    r1 = list(rsi_series(closes, 3))
    streak = [0.0] * (n)
    for i in range(1, n):
            if (closes[i] > closes[(i - 1)]):
                streak[i] = ((streak[(i - 1)] + 1) if (streak[(i - 1)] >= 0) else 1)
            elif (closes[i] < closes[(i - 1)]):
                streak[i] = ((streak[(i - 1)] - 1) if (streak[(i - 1)] <= 0) else (-1))
            else:
                streak[i] = 0
    r2 = list(rsi_series(streak, 2))
    roc = [float("nan")] * (n)
    for i in range(1, n):
        roc[i] = ((100.0 * (closes[i] - closes[(i - 1)])) / closes[(i - 1)])
    for i in range(0, n):
            if (((not math.isfinite(r1[i])) or (not math.isfinite(r2[i]))) or (i < 100)):
                continue
            cnt = 0
            for k in range(0, 100):
                if (math.isfinite(roc[(i - int(k))]) and (roc[(i - int(k))] <= roc[i])):
                    cnt += 1
            out[i] = (((r1[i] + r2[i]) + cnt) / 3.0)
    return out

def ind_coppock_curve(closes, roc1=14, roc2=11, wma=10):
    out = [float("nan")] * (len(closes))
    def roc(p):
        o = [float("nan")] * (len(closes))
        for i in range(int(p), len(closes)):
            if (closes[(i - int(p))] != 0.0):
                o[i] = ((100.0 * (closes[i] - closes[(i - int(p))])) / closes[(i - int(p))])
        return o
    a = roc(roc1)
    b = roc(roc2)
    sum_ = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(a[i]) and math.isfinite(b[i])):
            sum_[i] = (a[i] + b[i])
    wsum = ((float(wma) * (wma + 1)) / 2.0)
    for i in range(int((wma - 1)), len(closes)):
            s = 0.0
            ok = True
            for k in range(0, wma):
                    if (not math.isfinite(sum_[(i - int(k))])):
                        ok = False
                    s += ((wma - k) * sum_[(i - int(k))])
            if ok:
                out[i] = (s / wsum)
    return out

def ind_correlation(series, period=20):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            mx = ((period - 1) / 2.0)
            my = 0.0
            for j in range(0, period):
                my += c[(i - int(j))]
            my /= period
            num = 0.0
            dx = 0.0
            dy = 0.0
            for j in range(0, period):
                    x = (j - mx)
                    y = (c[((i - int((period - 1))) + int(j))] - my)
                    num += (x * y)
                    dx += (x * x)
                    dy += (y * y)
            den = math.sqrt((dx * dy))
            o[i] = ((num / den) if (den != 0.0) else 0.0)
    return o

def ind_correlation_coefficient(closes, period=14):
    out = [float("nan")] * (len(closes))
    for i in range(int((period - 1)), len(closes)):
            mx = 0.0
            my = 0.0
            for k in range(0, period):
                    mx += closes[((i - int((period - 1))) + int(k))]
                    my += float((k + 1))
            mx /= period
            my /= period
            sxy = 0.0
            sxx = 0.0
            syy = 0.0
            for k in range(0, period):
                    dx = (closes[((i - int((period - 1))) + int(k))] - mx)
                    dy = (float((k + 1)) - my)
                    sxy += (dx * dy)
                    sxx += (dx * dx)
                    syy += (dy * dy)
            out[i] = (0.0 if ((sxx == 0.0) or (syy == 0.0)) else (sxy / math.sqrt((sxx * syy))))
    return out

def ind_covariance(series, period=20):
    c = list(_closes(series))
    v = list(_volumes(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            mc = 0.0
            mv = 0.0
            for j in range(0, period):
                    mc += c[(i - int(j))]
                    mv += v[(i - int(j))]
            mc /= period
            mv /= period
            s = 0.0
            for j in range(0, period):
                s += ((c[(i - int(j))] - mc) * (v[(i - int(j))] - mv))
            o[i] = (s / period)
    return o

def ind_cumulative_volume_delta(series, period=1):
    o = [float("nan")] * (len(series))
    acc = 0.0
    for i in range(0, len(series)):
            range_ = (series[i][1] - series[i][2])
            clv = ((((series[i][3] - series[i][2]) - (series[i][1] - series[i][3])) / range_) if (range_ != 0.0) else 0.0)
            acc += (clv * series[i][4])
            o[i] = acc
    return o

def ind_cutler_rsi(closes, period=14):
    n = len(closes)
    out = [float("nan")] * (n)
    if ((n < int((period + 1))) or (period <= 0)):
        return out
    g = [0.0] * (n)
    l = [0.0] * (n)
    for i in range(1, n):
            d = (closes[i] - closes[(i - 1)])
            g[i] = (d if (d > 0) else 0.0)
            l[i] = ((-d) if (d < 0) else 0.0)
    ag = list(sma_30e386ad(g, period))
    al = list(sma_30e386ad(l, period))
    for i in range(0, n):
            if ((not math.isfinite(ag[i])) or (not math.isfinite(al[i]))):
                continue
            den = (ag[i] + al[i])
            out[i] = (50.0 if (den == 0.0) else ((100.0 * ag[i]) / den))
    return out

def ind_cyber_cycle(closes, dummy=0):
    n = len(closes)
    out = [float("nan")] * (n)
    a = 0.07
    sm = [0.0] * (n)
    cy = [0.0] * (n)
    for i in range(0, n):
            c0 = closes[i]
            c1 = (closes[(i - 1)] if (i >= 1) else c0)
            c2 = (closes[(i - 2)] if (i >= 2) else c0)
            c3 = (closes[(i - 3)] if (i >= 3) else c0)
            sm[i] = ((((c0 + (2.0 * c1)) + (2.0 * c2)) + c3) / 6.0)
            s1 = (sm[(i - 1)] if (i >= 1) else sm[i])
            s2 = (sm[(i - 2)] if (i >= 2) else sm[i])
            y1 = (cy[(i - 1)] if (i >= 1) else 0.0)
            y2 = (cy[(i - 2)] if (i >= 2) else 0.0)
            cy[i] = (((((1.0 - (a / 2.0)) * (1.0 - (a / 2.0))) * ((sm[i] - (2.0 * s1)) + s2)) + ((2.0 * (1.0 - a)) * y1)) - (((1.0 - a) * (1.0 - a)) * y2))
            if (i >= 7):
                out[i] = cy[i]
    return out

def ind_dema(closes, period):
    e1 = list(ema_v(closes, period))
    e2 = list(ema_v(e1, period))
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(e1[i]) and math.isfinite(e2[i])):
            o[i] = ((2.0 * e1[i]) - e2[i])
    return o

def ind_dpo(closes, period):
    sma = list(sma_v(closes, period))
    o = [float("nan")] * (len(closes))
    shift = ((period // 2) + 1)
    for i in range(0, len(closes)):
            if (i < int(shift)):
                continue
            if math.isfinite(sma[(i - int(shift))]):
                o[i] = (closes[i] - sma[(i - int(shift))])
    return o

def ind_dss(s, period=10, smooth=3):
    h = list(_highs(s))
    l = list(_lows(s))
    c = list(_closes(s))
    k = list(stoch_k(h, l, c, period))
    return ema_51fe74d0(ema_51fe74d0(k, smooth), smooth)

def ind_dx(series, period):
    return dx_v(series, period)

def ind_demarker(s, period=14):
    n = len(s)
    dmax = [0.0] * (n)
    dmin = [0.0] * (n)
    for i in range(1, n):
            up = (s[i][1] - s[(i - 1)][1])
            dn = (s[(i - 1)][2] - s[i][2])
            dmax[i] = (up if ((up > 0.0) and (up > dn)) else 0.0)
            dmin[i] = (dn if ((dn > 0.0) and (dn > up)) else 0.0)
    amax = list(sma_30e386ad(dmax, period))
    amin = list(sma_30e386ad(dmin, period))
    out = [float("nan")] * (n)
    for i in range(0, n):
            if ((not math.isfinite(amax[i])) or (not math.isfinite(amin[i]))):
                continue
            den = (amax[i] + amin[i])
            out[i] = (50.0 if (den == 0.0) else ((100.0 * amax[i]) / den))
    return out

def ind_decycler(closes, period=10):
    hp = [float("nan")] * (len(closes))
    m48 = list(sma_30e386ad(closes, 48))
    for i in range(0, len(closes)):
        if math.isfinite(m48[i]):
            hp[i] = (closes[i] - m48[i])
    ss = list(super_smoother(hp, period))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(ss[i]) and math.isfinite(m48[i])):
            out[i] = (ss[i] + m48[i])
    return out

def ind_demand_index(series, period=14):
    bp = [0.0] * (len(series))
    sp = [0.0] * (len(series))
    for i in range(0, len(series)):
            range_ = (series[i][1] - series[i][2])
            clv = ((((series[i][3] - series[i][2]) - (series[i][1] - series[i][3])) / range_) if (range_ != 0.0) else 0.0)
            mf = (clv * series[i][4])
            if (mf >= 0):
                bp[i] = mf
            else:
                sp[i] = (-mf)
    sbp = list(sma_58520e20(bp, period))
    ssp = list(sma_58520e20(sp, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            tot = (sbp[i] + ssp[i])
            if (math.isfinite(sbp[i]) and (tot != 0.0)):
                o[i] = ((100.0 * (sbp[i] - ssp[i])) / tot)
    return o

def ind_detrended_price_oscillator(closes, period=20):
    m = list(sma_30e386ad(closes, period))
    shift = ((period // 2) + 1)
    out = [float("nan")] * (len(closes))
    for i in range(int(shift), len(closes)):
            j = (i - int(shift))
            if math.isfinite(m[j]):
                out[i] = (closes[i] - m[j])
    return out

def ind_disparity_index(closes, period=20):
    m = list(sma_30e386ad(closes, period))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(m[i]) and (m[i] != 0.0)):
            out[i] = ((100.0 * (closes[i] - m[i])) / m[i])
    return out

def ind_dominant_cycle(closes, dummy=0):
    n = len(closes)
    out = [float("nan")] * (n)
    a = 0.07
    sm = [0.0] * (n)
    cy = [0.0] * (n)
    for i in range(0, n):
            c0 = closes[i]
            c1 = (closes[(i - 1)] if (i >= 1) else c0)
            c2 = (closes[(i - 2)] if (i >= 2) else c0)
            c3 = (closes[(i - 3)] if (i >= 3) else c0)
            sm[i] = ((((c0 + (2.0 * c1)) + (2.0 * c2)) + c3) / 6.0)
            s1 = (sm[(i - 1)] if (i >= 1) else sm[i])
            s2 = (sm[(i - 2)] if (i >= 2) else sm[i])
            y1 = (cy[(i - 1)] if (i >= 1) else 0.0)
            y2 = (cy[(i - 2)] if (i >= 2) else 0.0)
            cy[i] = (((((1.0 - (a / 2.0)) * (1.0 - (a / 2.0))) * ((sm[i] - (2.0 * s1)) + s2)) + ((2.0 * (1.0 - a)) * y1)) - (((1.0 - a) * (1.0 - a)) * y2))
    for i in range(50, n):
            cross = 0
            for k in range((i - 49), (i + 1)):
                if ((cy[k] >= 0.0) != (cy[(k - 1)] >= 0.0)):
                    cross += 1
            p = (20.0 if (cross == 0) else (100.0 / cross))
            if (p < 10.0):
                p = 10.0
            if (p > 40.0):
                p = 40.0
            out[i] = p
    return out

def ind_dominant_cycle_period(series, period=50):
    c = list(_closes(series))
    m = list(sma_58520e20(c, 10))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if ((i < int((period - 1))) or (not math.isfinite(m[i]))):
                continue
            crossings = 0
            prev = 0.0
            have_prev = False
            for j in range((i - int((period - 1))), (i + 1)):
                    if (not math.isfinite(m[j])):
                        continue
                    d = (c[j] - m[j])
                    if (have_prev and (((prev < 0) and (d >= 0)) or ((prev > 0) and (d <= 0)))):
                        crossings += 1
                    prev = d
                    have_prev = True
            if (crossings > 0):
                o[i] = ((2.0 * period) / crossings)
    return o

def ind_donchian_channels(series, period=20):
    h = list(_highs(series))
    l = list(_lows(series))
    r = SimpleNamespace(upper=[], middle=[], lower=[])
    r.upper = list(hh(h, period))
    r.lower = list(ll(l, period))
    r.middle = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if math.isfinite(r.upper[i]):
            r.middle[i] = ((r.upper[i] + r.lower[i]) / 2.0)
    return r

def ind_donchian_lower(series, period):
    o = [float("nan")] * (len(series))
    lo = list(_lows(series))
    for i in range(0, len(series)):
        if ((i + 1) >= int(period)):
            o[i] = lowest_v(lo, i, period)
    return o

def ind_donchian_middle(series, period):
    o = [float("nan")] * (len(series))
    hi = list(_highs(series))
    lo = list(_lows(series))
    for i in range(0, len(series)):
        if ((i + 1) >= int(period)):
            o[i] = ((highest_v(hi, i, period) + lowest_v(lo, i, period)) / 2.0)
    return o

def ind_donchian_upper(series, period):
    o = [float("nan")] * (len(series))
    hi = list(_highs(series))
    for i in range(0, len(series)):
        if ((i + 1) >= int(period)):
            o[i] = highest_v(hi, i, period)
    return o

def ind_double_stochastic(s, period=14, short_period=5, smooth=3):
    h = list(_highs(s))
    l = list(_lows(s))
    c = list(_closes(s))
    k1 = list(stoch_k(h, l, c, period))
    k2 = list(stoch_k(h, l, c, short_period))
    avg = [float("nan")] * (len(c))
    for i in range(0, len(c)):
        if (math.isfinite(k1[i]) and math.isfinite(k2[i])):
            avg[i] = ((k1[i] + k2[i]) / 2.0)
    return sma_30e386ad(avg, smooth)

def ind_dynamic_momentum_index(closes, period=14):
    n = len(closes)
    out = [float("nan")] * (n)
    if (n < 15):
        return out
    sd5 = list(stddev_8463129b(closes, 5))
    sd14 = list(stddev_8463129b(closes, 14))
    ag = 0.0
    al = 0.0
    have = False
    for i in range(1, n):
            d = (closes[i] - closes[(i - 1)])
            g = (d if (d > 0) else 0.0)
            l = ((-d) if (d < 0) else 0.0)
            ratio = 1.0
            if ((math.isfinite(sd5[i]) and math.isfinite(sd14[i])) and (sd14[i] != 0.0)):
                ratio = (sd5[i] / sd14[i])
            p = int(round((period * ratio)))
            if (p < 5):
                p = 5
            if (p > 30):
                p = 30
            a = (1.0 / p)
            if (not have):
                    if (i >= int(period)):
                            sg = 0.0
                            sl = 0.0
                            for k in range(((i - int(period)) + 1), (i + 1)):
                                    dd = (closes[k] - closes[(k - 1)])
                                    sg += (dd if (dd > 0) else 0.0)
                                    sl += ((-dd) if (dd < 0) else 0.0)
                            ag = (sg / period)
                            al = (sl / period)
                            have = True
                    else:
                        continue
            else:
                    ag = ((a * g) + ((1.0 - a) * ag))
                    al = ((a * l) + ((1.0 - a) * al))
            den = (ag + al)
            out[i] = (50.0 if (den == 0.0) else ((100.0 * ag) / den))
    return out

def ind_ema(closes, period):
    return ema_v(closes, period)

def ind_ease_of_movement(series, period=14):
    raw = [0.0] * (len(series))
    for i in range(1, len(series)):
            mid = ((series[i][1] + series[i][2]) / 2.0)
            pmid = ((series[(i - 1)][1] + series[(i - 1)][2]) / 2.0)
            box = ((series[i][4] / 1000000.0) / (series[i][1] - series[i][2]))
            if (box != 0.0):
                raw[i] = ((mid - pmid) / box)
    return sma_58520e20(raw, period)

def ind_efficiency_ratio(series, period=10):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int(period)):
                continue
            net = abs((c[i] - c[(i - int(period))]))
            tot = 0.0
            for j in range(0, period):
                tot += abs((c[(i - int(j))] - c[((i - int(j)) - 1)]))
            o[i] = ((net / tot) if (tot != 0.0) else 0.0)
    return o

def ind_ehlers_decycler(closes, period):
    o = [float("nan")] * (len(closes))
    if (period < 2):
        period = 2
    pi = 3.141592653589793
    w = (((0.707 * 2.0) * pi) / period)
    a1 = (((math.cos(w) + math.sin(w)) - 1.0) / math.sin(w))
    def px(i, lag):
        return (closes[(i - lag)] if (i >= lag) else closes[0])
    hp1 = 0.0
    hp2 = 0.0
    dec_prev = 0.0
    c = (1.0 - (a1 / 2.0))
    for i in range(0, len(closes)):
            hp = ((((c * c) * ((px(i, 0) - (2.0 * px(i, 1))) + px(i, 2))) + ((2.0 * (1.0 - a1)) * hp1)) - (((1.0 - a1) * (1.0 - a1)) * hp2))
            dec = (((a1 / 2.0) * (hp + hp1)) + ((1.0 - a1) * dec_prev))
            hp2 = hp1
            hp1 = hp
            dec_prev = dec
            o[i] = dec
    return o

def ind_ehlers_smoothed_rsi(closes, period=14):
    rsi = list(rsi_series(closes, period))
    return super_smoother(rsi, period)

def ind_ehlers_super_smoother(closes, period):
    o = [float("nan")] * (len(closes))
    if (period < 2):
        period = 2
    if (len(closes) < 3):
        return o
    pi = 3.141592653589793
    a1 = math.exp((((-1.4142135623730951) * pi) / period))
    b1 = ((2.0 * a1) * math.cos(((1.4142135623730951 * pi) / period)))
    c2 = b1
    c3 = ((-a1) * a1)
    c1 = ((1.0 - c2) - c3)
    s1 = closes[1]
    s2 = closes[0]
    for i in range(2, len(closes)):
            v = ((((c1 * (closes[i] + closes[(i - 1)])) / 2.0) + (c2 * s1)) + (c3 * s2))
            s2 = s1
            s1 = v
            o[i] = v
    return o

def ind_ehlers_trendline(closes, alpha):
    o = [float("nan")] * (len(closes))
    a = alpha
    c1 = (a - ((a * a) / 4.0))
    c2 = ((0.5 * a) * a)
    c3 = (a - ((0.75 * a) * a))
    c4 = (2.0 * (1.0 - a))
    c5 = ((1.0 - a) * (1.0 - a))
    def px(i, lag):
        return (closes[(i - lag)] if (i >= lag) else closes[0])
    def pv(i, lag):
        return (o[(i - lag)] if ((i >= lag) and math.isfinite(o[(i - lag)])) else 0.0)
    for i in range(0, len(closes)):
            if (i < 2):
                    o[i] = closes[i]
                    continue
            o[i] = (((((c1 * px(i, 0)) + (c2 * px(i, 1))) - (c3 * px(i, 2))) + (c4 * pv(i, 1))) - (c5 * pv(i, 2)))
    return o

def ind_elder_force_index(s, period=13):
    c = list(_closes(s))
    v = list(_volumes(s))
    f = [float("nan")] * (len(c))
    for i in range(1, len(c)):
        f[i] = ((c[i] - c[(i - 1)]) * v[i])
    return ema_51fe74d0(f, period)

def ind_elder_impulse(s, ema_period=13, fast=12, slow=26):
    c = list(_closes(s))
    e = list(ema_51fe74d0(c, ema_period))
    ef = list(ema_51fe74d0(c, fast))
    es = list(ema_51fe74d0(c, slow))
    macd = [float("nan")] * (len(c))
    for i in range(0, len(c)):
        if (math.isfinite(ef[i]) and math.isfinite(es[i])):
            macd[i] = (ef[i] - es[i])
    hist = list(ema_51fe74d0(macd, 9))
    sig = [float("nan")] * (len(c))
    for i in range(0, len(c)):
        if (math.isfinite(macd[i]) and math.isfinite(hist[i])):
            sig[i] = (macd[i] - hist[i])
    out = [float("nan")] * (len(c))
    for i in range(2, len(c)):
            if ((((not math.isfinite(e[i])) or (not math.isfinite(e[(i - 1)]))) or (not math.isfinite(sig[i]))) or (not math.isfinite(sig[(i - 1)]))):
                continue
            up = ((e[i] > e[(i - 1)]) and (sig[i] > sig[(i - 1)]))
            dn = ((e[i] < e[(i - 1)]) and (sig[i] < sig[(i - 1)]))
            out[i] = (1.0 if up else ((-1.0) if dn else 0.0))
    return out

def ind_elder_ray_bear(series, period):
    ema = list(ema_v(_closes(series), period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if math.isfinite(ema[i]):
            o[i] = (series[i][2] - ema[i])
    return o

def ind_elder_ray_bull(series, period):
    ema = list(ema_v(_closes(series), period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if math.isfinite(ema[i]):
            o[i] = (series[i][1] - ema[i])
    return o

def ind_elder_safe_zone(series, period, mult):
    atr = list(atr_v(series, period))
    o = [float("nan")] * (len(series))
    lo = list(_lows(series))
    for i in range(0, len(series)):
        if (((i + 1) >= int(period)) and math.isfinite(atr[i])):
            o[i] = (lowest_v(lo, i, period) - (mult * atr[i]))
    return o

def ind_ergodic_oscillator(closes, long_period=5, short_period=3):
    mom = [float("nan")] * (len(closes))
    absmom = [float("nan")] * (len(closes))
    for i in range(1, len(closes)):
            mom[i] = (closes[i] - closes[(i - 1)])
            absmom[i] = abs(mom[i])
    num = list(ema_51fe74d0(ema_51fe74d0(mom, long_period), short_period))
    den = list(ema_51fe74d0(ema_51fe74d0(absmom, long_period), short_period))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if ((math.isfinite(num[i]) and math.isfinite(den[i])) and (den[i] != 0.0)):
            out[i] = ((100.0 * num[i]) / den[i])
    return out

def ind_even_better_sinewave(closes, period=10, hp_period=48):
    hp = [float("nan")] * (len(closes))
    m = list(sma_30e386ad(closes, hp_period))
    for i in range(0, len(closes)):
        if math.isfinite(m[i]):
            hp[i] = (closes[i] - m[i])
    rf = list(super_smoother(hp, period))
    n = len(closes)
    r = SimpleNamespace(sine=[], lead_sine=[])
    r.sine = [float("nan")] * (n)
    r.lead_sine = [float("nan")] * (n)
    for i in range(1, n):
            if ((not math.isfinite(rf[i])) or (not math.isfinite(rf[(i - 1)]))):
                continue
            q = (rf[i] - rf[(i - 1)])
            mag = math.sqrt(((rf[i] * rf[i]) + (q * q)))
            if (mag == 0.0):
                continue
            r.sine[i] = (rf[i] / mag)
            r.lead_sine[i] = (q / mag)
    return r

def ind_fama(closes, fastlimit, slowlimit):
    det = [0.0] * (len(closes))
    def cp(i, lag):
        return (closes[(i - lag)] if (i >= lag) else closes[0])
    def dp(i, lag):
        return (det[(i - lag)] if (i >= lag) else 0.0)
    for i in range(0, len(closes)):
        det[i] = (((((0.0962 * cp(i, 0)) + (0.5769 * cp(i, 2))) - (0.5769 * cp(i, 4))) - (0.0962 * cp(i, 6))) * 0.54)
    alpha = [slowlimit] * (len(closes))
    for i in range(0, len(closes)):
            q1 = ((((0.0962 * det[i]) + (0.5769 * dp(i, 2))) - (0.5769 * dp(i, 4))) - (0.0962 * dp(i, 6)))
            i1 = dp(i, 3)
            phase = math.atan2(q1, i1)
            a = (slowlimit + ((fastlimit - slowlimit) * (abs(phase) / 3.141592653589793)))
            if (a < slowlimit):
                    a = slowlimit
            if (a > fastlimit):
                    a = fastlimit
            alpha[i] = a
    mama = [float("nan")] * (len(closes))
    prev = float("nan")
    for i in range(0, len(closes)):
            if (not math.isfinite(prev)):
                    prev = closes[i]
                    mama[i] = prev
            else:
                    prev = ((alpha[i] * closes[i]) + ((1.0 - alpha[i]) * prev))
                    mama[i] = prev
    o = [float("nan")] * (len(closes))
    fprev = float("nan")
    for i in range(0, len(closes)):
            if (not math.isfinite(mama[i])):
                continue
            if (not math.isfinite(fprev)):
                    fprev = mama[i]
                    o[i] = fprev
                    continue
            fa = (0.5 * alpha[i])
            fprev = ((fa * mama[i]) + ((1.0 - fa) * fprev))
            o[i] = fprev
    return o

def ind_frama(closes, period):
    o = [float("nan")] * (len(closes))
    if (period < 2):
        period = 2
    half = (period // 2)
    prev = float("nan")
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            n1 = (highest_v(closes, i, half) - lowest_v(closes, i, half))
            n2 = 0.0
            for j in range((((i + 1) - int(half)) + 1), (i + 1)):
                n2 += abs((closes[j] - closes[(j - 1)]))
            n3 = 0.0
            for j in range((((i + 1) - int(period)) + 1), ((i - int(half)) + 1)):
                n3 += abs((closes[j] - closes[(j - 1)]))
            n = (((n1 + n2) + n3) / 2.0)
            hh = highest_v(closes, i, period)
            ll = lowest_v(closes, i, period)
            dim = (((math.log(n) - math.log((hh - ll))) / math.log(2.0)) if ((n > 0.0) and ((hh - ll) > 0.0)) else 1.0)
            alpha = math.exp(((-4.6) * (dim - 1.0)))
            if (alpha < 0.01):
                alpha = 0.01
            if (alpha > 1.0):
                alpha = 1.0
            if (not math.isfinite(prev)):
                    prev = closes[i]
                    o[i] = prev
                    continue
            prev = (prev + (alpha * (closes[i] - prev)))
            o[i] = prev
    return o

def ind_fibonacci_pivot_points(series, period=1):
    r = SimpleNamespace(pivot=[], r1=[], s1=[])
    r.pivot = [float("nan")] * (len(series))
    r.r1 = [float("nan")] * (len(series))
    r.s1 = [float("nan")] * (len(series))
    for i in range(1, len(series)):
            range_ = (series[(i - 1)][1] - series[(i - 1)][2])
            p = (((series[(i - 1)][1] + series[(i - 1)][2]) + series[(i - 1)][3]) / 3.0)
            r.pivot[i] = p
            r.r1[i] = (p + (0.382 * range_))
            r.s1[i] = (p - (0.382 * range_))
    return r

def ind_fisher_transform(closes, period=10):
    out = [float("nan")] * (len(closes))
    prev = 0.0
    for i in range(0, len(closes)):
            if (i < int((period - 1))):
                continue
            hi = highest(closes, i, period)
            lo = lowest(closes, i, period)
            x = (0.0 if (hi == lo) else (((2.0 * (closes[i] - lo)) / (hi - lo)) - 1.0))
            if (x > 0.999):
                x = 0.999
            if (x < (-0.999)):
                x = (-0.999)
            f = ((0.5 * math.log(((1.0 + x) / (1.0 - x)))) + (0.5 * prev))
            out[i] = f
            prev = f
    return out

def ind_fractal_dimension(series, period=50):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            mean = 0.0
            for j in range(0, period):
                mean += c[(i - int(j))]
            mean /= period
            mx = (-1e300)
            mn = 1e300
            sq = 0.0
            dev = 0.0
            for j in range(0, period):
                    dev += (c[(i - int(j))] - mean)
                    mx = max(mx, dev)
                    mn = min(mn, dev)
                    d = (c[(i - int(j))] - mean)
                    sq += (d * d)
            sd = math.sqrt((sq / period))
            rs = (((mx - mn) / sd) if (sd > 0) else 0.0)
            if (rs > 0):
                o[i] = (2.0 - (math.log(rs) / math.log((period / 2.0))))
    return o

def ind_fractal_dimension_index(closes, period):
    o = [float("nan")] * (len(closes))
    if (period < 2):
        period = 2
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            sum_ = 0.0
            for j in range((((i + 1) - int(period)) + 1), (i + 1)):
                sum_ += abs((closes[j] - closes[(j - 1)]))
            if (sum_ <= 0.0):
                    o[i] = 1.0
                    continue
            o[i] = (1.0 + ((math.log(sum_) - math.log(2.0)) / math.log(float(period))))
    return o

def ind_fractal_down(series):
    o = [float("nan")] * (len(series))
    for i in range(2, (len(series) - 2)):
            l = series[i][2]
            if ((((l < series[(i - 1)][2]) and (l < series[(i - 2)][2])) and (l < series[(i + 1)][2])) and (l < series[(i + 2)][2])):
                o[i] = l
    return o

def ind_fractal_up(series):
    o = [float("nan")] * (len(series))
    for i in range(2, (len(series) - 2)):
            h = series[i][1]
            if ((((h > series[(i - 1)][1]) and (h > series[(i - 2)][1])) and (h > series[(i + 1)][1])) and (h > series[(i + 2)][1])):
                o[i] = h
    return o

def ind_gann_hilo_activator(s, period=3):
    n = len(s)
    out = [float("nan")] * (n)
    up = True
    have = False
    act = 0.0
    for i in range(int(period), n):
            hi = (-1e300)
            lo = 1e300
            for k in range(1, (period + 1)):
                    hi = max(hi, s[(i - int(k))][1])
                    lo = min(lo, s[(i - int(k))][2])
            if (not have):
                    up = True
                    act = lo
                    have = True
            if up:
                    if (s[i][3] < act):
                            up = False
                            act = hi
                    else:
                        act = lo
            else:
                    if (s[i][3] > act):
                            up = True
                            act = lo
                    else:
                        act = hi
            out[i] = act
    return out

def ind_gann_swing_oscillator(s, dummy=0):
    n = len(s)
    out = [float("nan")] * (n)
    state = 0.0
    for i in range(1, n):
            up = ((s[i][1] > s[(i - 1)][1]) and (s[i][2] > s[(i - 1)][2]))
            dn = ((s[i][1] < s[(i - 1)][1]) and (s[i][2] < s[(i - 1)][2]))
            if up:
                state = 1.0
            elif dn:
                state = (-1.0)
            out[i] = state
    return out

def ind_garman_klass_volatility(series, period=20):
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            s = 0.0
            ok = True
            for j in range(0, period):
                    b = series[(i - int(j))]
                    if ((((b[1] <= 0) or (b[2] <= 0)) or (b[0] <= 0)) or (b[3] <= 0)):
                            ok = False
                            break
                    lhl = math.log((b[1] / b[2]))
                    lco = math.log((b[3] / b[0]))
                    s += (((0.5 * lhl) * lhl) - ((((2.0 * math.log(2.0)) - 1.0) * lco) * lco))
            if (ok and (s > 0)):
                o[i] = ((100.0 * math.sqrt((s / period))) * math.sqrt(252.0))
            elif ok:
                o[i] = 0.0
    return o

def ind_gator(closes):
    r = SimpleNamespace(upper=[], lower=[])
    def shifted(p, sh):
        s = list(smma_v(closes, p))
        o = [float("nan")] * (len(closes))
        for i in range(0, len(closes)):
            if ((i >= int(sh)) and math.isfinite(s[(i - int(sh))])):
                o[i] = s[(i - int(sh))]
        return o
    jaw = shifted(13, 8)
    teeth = shifted(8, 5)
    lips = shifted(5, 3)
    r.upper = [float("nan")] * (len(closes))
    r.lower = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
            if (math.isfinite(jaw[i]) and math.isfinite(teeth[i])):
                r.upper[i] = abs((jaw[i] - teeth[i]))
            if (math.isfinite(teeth[i]) and math.isfinite(lips[i])):
                r.lower[i] = (-abs((teeth[i] - lips[i])))
    return r

def ind_gaussian_ma(closes, period):
    o = [float("nan")] * (len(closes))
    if (period < 1):
        period = 1
    sigma = (period / 6.0)
    centre = ((period - 1) / 2.0)
    ws = 0.0
    w = [0.0] * (int(period))
    for i in range(0, period):
            w[int(i)] = math.exp((((-0.5) * ((i - centre) * (i - centre))) / (sigma * sigma)))
            ws += w[int(i)]
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            s = 0.0
            for j in range(0, period):
                s += (closes[((i - int((period - 1))) + int(j))] * w[int(j)])
            o[i] = (s / ws)
    return o

def ind_gopalakrishnan_range_index(series, period=20):
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            s = 0.0
            ok = True
            for j in range(0, period):
                    b = series[(i - int(j))]
                    if ((b[1] <= 0) or (b[2] <= 0)):
                            ok = False
                            break
                    s += math.log((b[1] / b[2]))
            if ok:
                o[i] = ((100.0 * s) / period)
    return o

def ind_guppy_mma(closes):
    r = SimpleNamespace(lines=[])
    ps = [3, 5, 8, 10, 12, 15, 30, 35, 40, 45, 50, 60]
    for k in range(0, 12):
        r.lines.append(ema_v(closes, ps[k]))
    return r

def ind_hma(closes, period):
    w1 = list(wma_v(closes, (period // 2)))
    w2 = list(wma_v(closes, period))
    d = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(w1[i]) and math.isfinite(w2[i])):
            d[i] = ((2.0 * w1[i]) - w2[i])
    sq = int(math.sqrt(float(period)))
    if (sq < 1):
        sq = 1
    return wma_v(d, sq)

def ind_half_trend(series, amplitude, channelDeviation):
    atr = list(atr_v(series, 100))
    o = [float("nan")] * (len(series))
    if (not series):
        return o
    up = 0.0
    dn = 0.0
    trend_up = True
    for i in range(0, len(series)):
            if (not math.isfinite(atr[i])):
                continue
            hh = highest_v(_highs(series), i, max(1, amplitude))
            ll = lowest_v(_lows(series), i, max(1, amplitude))
            dev = ((atr[i] * channelDeviation) / 2.0)
            upb = (ll + dev)
            dnb = (hh - dev)
            if ((i == 0) or (not math.isfinite(o[(i - 1)]))):
                    up = upb
                    dn = dnb
            else:
                    up = (max(up, upb) if (series[(i - 1)][3] > up) else upb)
                    dn = (min(dn, dnb) if (series[(i - 1)][3] < dn) else dnb)
                    if (trend_up and (series[i][3] < dn)):
                        trend_up = False
                    elif ((not trend_up) and (series[i][3] > up)):
                        trend_up = True
            o[i] = (up if trend_up else dn)
    return o

def ind_high_low_range(series, period=20):
    h = list(_highs(series))
    l = list(_lows(series))
    c = list(_closes(series))
    hhv = list(hh(h, period))
    llv = list(ll(l, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if (math.isfinite(hhv[i]) and (c[i] != 0.0)):
            o[i] = ((100.0 * (hhv[i] - llv[i])) / c[i])
    return o

def ind_historical_volatility(series, period=20):
    lr = list(logret(_closes(series)))
    sd = list(stddev_7bc07ae7(lr, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if math.isfinite(sd[i]):
            o[i] = ((100.0 * sd[i]) * math.sqrt(252.0))
    return o

def ind_hurst_exponent(series, period=50):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            mean = 0.0
            for j in range(0, period):
                mean += c[(i - int(j))]
            mean /= period
            mx = (-1e300)
            mn = 1e300
            s = 0.0
            dev = 0.0
            for j in range(0, period):
                    dev += (c[(i - int(j))] - mean)
                    mx = max(mx, dev)
                    mn = min(mn, dev)
                    d = (c[(i - int(j))] - mean)
                    s += (d * d)
            sd = math.sqrt((s / period))
            rs = (((mx - mn) / sd) if (sd > 0) else 0.0)
            if (rs > 0):
                o[i] = (math.log(rs) / math.log((period / 2.0)))
    return o

def ind_inertia(closes, period=20):
    rsi = list(rsi_series(closes, period))
    return sma_30e386ad(rsi, period)

def ind_intraday_intensity_index(series, period=21):
    ii = [0.0] * (len(series))
    for i in range(0, len(series)):
            range_ = (series[i][1] - series[i][2])
            if (range_ != 0.0):
                ii[i] = (((((2.0 * series[i][3]) - series[i][1]) - series[i][2]) / range_) * series[i][4])
    o = [float("nan")] * (len(series))
    s = 0.0
    for i in range(0, len(series)):
            s += ii[i]
            if (i >= int(period)):
                s -= ii[(i - int(period))]
            if (i >= int((period - 1))):
                o[i] = s
    return o

def ind_intraday_momentum_index(s, period=14):
    n = len(s)
    out = [float("nan")] * (n)
    for i in range(int((period - 1)), n):
            up = 0.0
            dn = 0.0
            for k in range(0, period):
                    d = (s[(i - int(k))][3] - s[(i - int(k))][0])
                    if (d > 0):
                        up += d
                    else:
                        dn -= d
            out[i] = (50.0 if ((up + dn) == 0.0) else ((100.0 * up) / (up + dn)))
    return out

def ind_inverse_fisher_transform(closes, period=14):
    rsi = list(rsi_series(closes, period))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
            if (not math.isfinite(rsi[i])):
                continue
            x = ((rsi[i] / 50.0) - 1.0)
            if (x > 0.999):
                x = 0.999
            if (x < (-0.999)):
                x = (-0.999)
            e = math.exp((2.0 * x))
            out[i] = (50.0 * (((e - 1.0) / (e + 1.0)) + 1.0))
    return out

def ind_jurik_moving_average(closes, period=20):
    return ema_51fe74d0(ema_51fe74d0(ema_51fe74d0(closes, period), period), period)

def ind_jurik_velocity(closes, period=14):
    roc = [float("nan")] * (len(closes))
    for i in range(1, len(closes)):
        if (closes[(i - 1)] != 0.0):
            roc[i] = ((100.0 * (closes[i] - closes[(i - 1)])) / closes[(i - 1)])
    return ema_51fe74d0(ema_51fe74d0(ema_51fe74d0(roc, period), period), period)

def ind_kama(closes, period, fast, slow):
    o = [float("nan")] * (len(closes))
    if (period < 1):
        period = 1
    fastsc = (2.0 / (fast + 1.0))
    slowsc = (2.0 / (slow + 1.0))
    prev = float("nan")
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            if (not math.isfinite(prev)):
                    prev = closes[i]
                    o[i] = prev
                    continue
            dir = abs((closes[i] - closes[((i + 1) - int(period))]))
            vol = 0.0
            for j in range((((i + 1) - int(period)) + 1), (i + 1)):
                vol += abs((closes[j] - closes[(j - 1)]))
            er = ((dir / vol) if (vol > 0.0) else 0.0)
            sc = ((er * (fastsc - slowsc)) + slowsc)
            sc = (sc * sc)
            prev = (prev + (sc * (closes[i] - prev)))
            o[i] = prev
    return o

def ind_kdj(s, period=9, smooth=3):
    h = list(_highs(s))
    l = list(_lows(s))
    c = list(_closes(s))
    n = len(c)
    r = SimpleNamespace(k=[], d=[], j=[])
    r.k = [float("nan")] * (n)
    r.d = [float("nan")] * (n)
    r.j = [float("nan")] * (n)
    k = 50.0
    d = 50.0
    for i in range(0, n):
            if (i < int((period - 1))):
                continue
            hi = h[i]
            lo = l[i]
            for kk in range(1, period):
                    hi = max(hi, h[(i - int(kk))])
                    lo = min(lo, l[(i - int(kk))])
            rsv = (50.0 if (hi == lo) else ((100.0 * (c[i] - lo)) / (hi - lo)))
            k = (((2.0 / 3.0) * k) + ((1.0 / 3.0) * rsv))
            d = (((2.0 / 3.0) * d) + ((1.0 / 3.0) * k))
            r.k[i] = k
            r.d[i] = d
            r.j[i] = ((3.0 * k) - (2.0 * d))
    return r

def ind_kst(closes, dummy=0):
    def roc(p):
        o = [float("nan")] * (len(closes))
        for i in range(int(p), len(closes)):
            if (closes[(i - int(p))] != 0.0):
                o[i] = ((100.0 * (closes[i] - closes[(i - int(p))])) / closes[(i - int(p))])
        return o
    a = list(sma_30e386ad(roc(10), 10))
    b = list(sma_30e386ad(roc(15), 10))
    c = list(sma_30e386ad(roc(20), 10))
    d = list(sma_30e386ad(roc(30), 9))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (((math.isfinite(a[i]) and math.isfinite(b[i])) and math.isfinite(c[i])) and math.isfinite(d[i])):
            out[i] = (((a[i] + (2.0 * b[i])) + (3.0 * c[i])) + (4.0 * d[i]))
    return out

def ind_kairi(closes, period=25):
    m = list(sma_30e386ad(closes, period))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(m[i]) and (m[i] != 0.0)):
            out[i] = ((100.0 * (closes[i] - m[i])) / m[i])
    return out

def ind_keltner_bandwidth(series, period=20, mult=2.0):
    tp = list(_typical(series))
    m = list(ema_239a7b94(tp, period))
    a = list(atr(series, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if ((math.isfinite(m[i]) and math.isfinite(a[i])) and (m[i] != 0.0)):
            o[i] = (((4.0 * mult) * a[i]) / m[i])
    return o

def ind_keltner_channels(series, period=20, mult=2.0):
    tp = list(_typical(series))
    m = list(ema_239a7b94(tp, period))
    a = list(atr(series, period))
    r = SimpleNamespace(upper=[], middle=[], lower=[])
    r.upper = [float("nan")] * (len(series))
    r.middle = list(m)
    r.lower = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if (math.isfinite(m[i]) and math.isfinite(a[i])):
                r.upper[i] = (m[i] + (mult * a[i]))
                r.lower[i] = (m[i] - (mult * a[i]))
    return r

def ind_kijun_sen(series, period):
    return mid_v(_highs(series), _lows(series), period)

def ind_klinger_volume_oscillator(series, period=13):
    vf = [0.0] * (len(series))
    for i in range(0, len(series)):
            trend = 0.0
            if (i > 0):
                trend = (1.0 if (((series[i][1] + series[i][2]) + series[i][3]) > ((series[(i - 1)][1] + series[(i - 1)][2]) + series[(i - 1)][3])) else (-1.0))
            dm = (((series[i][1] - series[i][2]) - (series[(i - 1)][1] - series[(i - 1)][2])) if (i > 0) else 0.0)
            cm = ((((abs((series[i][1] - series[(i - 1)][2])) + abs((series[i][2] - series[(i - 1)][1]))) + abs((series[i][1] - series[(i - 1)][3]))) + abs((series[i][2] - series[(i - 1)][3]))) if (i > 0) else 1.0)
            vf_raw = (((trend * series[i][4]) * abs((((2.0 * dm) / cm) - 1.0))) if (cm != 0.0) else 0.0)
            vf[i] = vf_raw
    r = SimpleNamespace(kvo=[], signal=[])
    r.kvo = [float("nan")] * (len(series))
    r.signal = [float("nan")] * (len(series))
    fast = list(ema_239a7b94(vf, 34))
    slow = list(ema_239a7b94(vf, 55))
    for i in range(0, len(series)):
        if (math.isfinite(fast[i]) and math.isfinite(slow[i])):
            r.kvo[i] = (fast[i] - slow[i])
        kv = list(r.kvo)
        for i in range(0, len(kv)):
            if (not math.isfinite(kv[i])):
                kv[i] = 0.0
        r.signal = list(ema_239a7b94(kv, period))
        for i in range(0, len(series)):
            if (not math.isfinite(r.kvo[i])):
                r.signal[i] = float("nan")
    return r

def ind_kurtosis(series, period=20):
    c = list(_closes(series))
    m = list(sma_58520e20(c, period))
    sd = list(stddev_7bc07ae7(c, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if ((not math.isfinite(m[i])) or (sd[i] == 0.0)):
                continue
            s = 0.0
            for j in range(0, period):
                    z = ((c[(i - int(j))] - m[i]) / sd[i])
                    s += (((z * z) * z) * z)
            o[i] = ((s / period) - 3.0)
    return o

def ind_lsma(closes, period):
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            sl = 0.0
            ic = 0.0
            v = 0.0
            r = 0.0
            sl, ic, v, r = linreg_parts(closes, i, period)
            o[i] = v
    return o

def ind_laguerre_filter(closes, gamma=0.8):
    n = len(closes)
    out = [float("nan")] * (n)
    g = gamma
    L0 = [0.0] * (n)
    L1 = [0.0] * (n)
    L2 = [0.0] * (n)
    L3 = [0.0] * (n)
    for i in range(0, n):
            p = closes[i]
            pL0 = (L0[(i - 1)] if i else p)
            pL1 = (L1[(i - 1)] if i else 0.0)
            pL2 = (L2[(i - 1)] if i else 0.0)
            pL3 = (L3[(i - 1)] if i else 0.0)
            L0[i] = (((1.0 - g) * p) + (g * pL0))
            L1[i] = ((((-g) * L0[i]) + pL0) + (g * pL1))
            L2[i] = ((((-g) * L1[i]) + pL1) + (g * pL2))
            L3[i] = ((((-g) * L2[i]) + pL2) + (g * pL3))
            out[i] = L0[i]
    return out

def ind_laguerre_rsi(closes, gamma=0.8):
    n = len(closes)
    out = [float("nan")] * (n)
    g = gamma
    L0 = [0.0] * (n)
    L1 = [0.0] * (n)
    L2 = [0.0] * (n)
    L3 = [0.0] * (n)
    for i in range(0, n):
            p = closes[i]
            pL0 = (L0[(i - 1)] if i else p)
            pL1 = (L1[(i - 1)] if i else 0.0)
            pL2 = (L2[(i - 1)] if i else 0.0)
            pL3 = (L3[(i - 1)] if i else 0.0)
            L0[i] = (((1.0 - g) * p) + (g * pL0))
            L1[i] = ((((-g) * L0[i]) + pL0) + (g * pL1))
            L2[i] = ((((-g) * L1[i]) + pL1) + (g * pL2))
            L3[i] = ((((-g) * L2[i]) + pL2) + (g * pL3))
            if (i == 0):
                continue
            cu = 0.0
            cd = 0.0
            cu += ((L0[i] - L1[i]) if (L0[i] > L1[i]) else 0.0)
            cd += ((L1[i] - L0[i]) if (L0[i] < L1[i]) else 0.0)
            cu += ((L1[i] - L2[i]) if (L1[i] > L2[i]) else 0.0)
            cd += ((L2[i] - L1[i]) if (L1[i] < L2[i]) else 0.0)
            cu += ((L2[i] - L3[i]) if (L2[i] > L3[i]) else 0.0)
            cd += ((L3[i] - L2[i]) if (L2[i] < L3[i]) else 0.0)
            out[i] = (50.0 if ((cu + cd) == 0.0) else ((100.0 * cu) / (cu + cd)))
    return out

def ind_linreg(closes, period):
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            sl = 0.0
            ic = 0.0
            v = 0.0
            r = 0.0
            sl, ic, v, r = linreg_parts(closes, i, period)
            o[i] = v
    return o

def ind_linreg_angle(closes, period):
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            sl = 0.0
            ic = 0.0
            v = 0.0
            r = 0.0
            sl, ic, v, r = linreg_parts(closes, i, period)
            o[i] = ((math.atan(sl) * 180.0) / 3.141592653589793)
    return o

def ind_linreg_intercept(closes, period):
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            sl = 0.0
            ic = 0.0
            v = 0.0
            r = 0.0
            sl, ic, v, r = linreg_parts(closes, i, period)
            o[i] = ic
    return o

def ind_linreg_slope(closes, period):
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            sl = 0.0
            ic = 0.0
            v = 0.0
            r = 0.0
            sl, ic, v, r = linreg_parts(closes, i, period)
            o[i] = sl
    return o

def ind_linear_regression_forecast(series, period=14):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    sx = ((period * (period - 1)) / 2.0)
    sxx = 0.0
    for j in range(0, period):
        sxx += (float(j) * j)
    den = ((period * sxx) - (sx * sx))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            sy = 0.0
            sxy = 0.0
            for j in range(0, period):
                    y = c[((i - int((period - 1))) + int(j))]
                    sy += y
                    sxy += (j * y)
            if (den == 0.0):
                continue
            slope = (((period * sxy) - (sx * sy)) / den)
            inter = ((sy - (slope * sx)) / period)
            o[i] = (inter + (slope * (period - 1)))
    return o

def ind_linear_regression_intercept(series, period=14):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    sx = ((period * (period - 1)) / 2.0)
    sxx = 0.0
    for j in range(0, period):
        sxx += (float(j) * j)
    den = ((period * sxx) - (sx * sx))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            sy = 0.0
            sxy = 0.0
            for j in range(0, period):
                    y = c[((i - int((period - 1))) + int(j))]
                    sy += y
                    sxy += (j * y)
            if (den != 0.0):
                    slope = (((period * sxy) - (sx * sy)) / den)
                    o[i] = ((sy - (slope * sx)) / period)
    return o

def ind_linear_regression_oscillator(closes, period=14):
    out = [float("nan")] * (len(closes))
    for i in range(int((period - 1)), len(closes)):
        out[i] = (closes[i] - linreg_value_at(closes, i, period))
    return out

def ind_linear_regression_slope(series, period=14):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    sx = ((period * (period - 1)) / 2.0)
    sxx = 0.0
    for j in range(0, period):
        sxx += (float(j) * j)
    den = ((period * sxx) - (sx * sx))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            sy = 0.0
            sxy = 0.0
            for j in range(0, period):
                    y = c[((i - int((period - 1))) + int(j))]
                    sy += y
                    sxy += (j * y)
            if (den != 0.0):
                o[i] = (((period * sxy) - (sx * sy)) / den)
    return o

def ind_macd(closes, fast=12, slow=26, signal=9):
    ef = list(ema_51fe74d0(closes, fast))
    es = list(ema_51fe74d0(closes, slow))
    r = SimpleNamespace(macd=[], signal=[], histogram=[])
    r.macd = [float("nan")] * (len(closes))
    r.signal = [float("nan")] * (len(closes))
    r.histogram = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(ef[i]) and math.isfinite(es[i])):
            r.macd[i] = (ef[i] - es[i])
    sig = list(ema_51fe74d0(r.macd, signal))
    r.signal = list(sig)
    for i in range(0, len(closes)):
        if (math.isfinite(r.macd[i]) and math.isfinite(sig[i])):
            r.histogram[i] = (r.macd[i] - sig[i])
    return r

def ind_macd_histogram(closes, fast=12, slow=26, signal=9):
    ef = list(ema_51fe74d0(closes, fast))
    es = list(ema_51fe74d0(closes, slow))
    macd = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(ef[i]) and math.isfinite(es[i])):
            macd[i] = (ef[i] - es[i])
    sig = list(ema_51fe74d0(macd, signal))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(macd[i]) and math.isfinite(sig[i])):
            out[i] = (macd[i] - sig[i])
    return out

def ind_macd_of_rsi(closes, rsi_period=14, fast=12, slow=26):
    rsi = list(rsi_series(closes, rsi_period))
    ef = list(ema_51fe74d0(rsi, fast))
    es = list(ema_51fe74d0(rsi, slow))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(ef[i]) and math.isfinite(es[i])):
            out[i] = (ef[i] - es[i])
    return out

def ind_ma_envelope_lower(closes, period, pct):
    sma = list(sma_v(closes, period))
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if math.isfinite(sma[i]):
            o[i] = (sma[i] * (1.0 - (pct / 100.0)))
    return o

def ind_ma_envelope_upper(closes, period, pct):
    sma = list(sma_v(closes, period))
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if math.isfinite(sma[i]):
            o[i] = (sma[i] * (1.0 + (pct / 100.0)))
    return o

def ind_mama(closes, fastlimit, slowlimit):
    o = [float("nan")] * (len(closes))
    det = [0.0] * (len(closes))
    def cp(i, lag):
        return (closes[(i - lag)] if (i >= lag) else closes[0])
    def dp(i, lag):
        return (det[(i - lag)] if (i >= lag) else 0.0)
    for i in range(0, len(closes)):
        det[i] = (((((0.0962 * cp(i, 0)) + (0.5769 * cp(i, 2))) - (0.5769 * cp(i, 4))) - (0.0962 * cp(i, 6))) * 0.54)
    alpha = [slowlimit] * (len(closes))
    for i in range(0, len(closes)):
            q1 = ((((0.0962 * det[i]) + (0.5769 * dp(i, 2))) - (0.5769 * dp(i, 4))) - (0.0962 * dp(i, 6)))
            i1 = dp(i, 3)
            phase = math.atan2(q1, i1)
            a = (slowlimit + ((fastlimit - slowlimit) * (abs(phase) / 3.141592653589793)))
            if (a < slowlimit):
                    a = slowlimit
            if (a > fastlimit):
                    a = fastlimit
            alpha[i] = a
    prev = float("nan")
    for i in range(0, len(closes)):
            if (not math.isfinite(prev)):
                    prev = closes[i]
                    o[i] = prev
            else:
                    prev = ((alpha[i] * closes[i]) + ((1.0 - alpha[i]) * prev))
                    o[i] = prev
    return o

def ind_mass_index(series, period=25):
    hl = [0.0] * (len(series))
    for i in range(0, len(series)):
        hl[i] = (series[i][1] - series[i][2])
    e = list(ema_239a7b94(hl, 9))
    ratio = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if (math.isfinite(e[i]) and (e[i] != 0.0)):
            ratio[i] = (hl[i] / e[i])
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            s = 0.0
            ok = True
            for j in range(0, period):
                    if (not math.isfinite(ratio[(i - int(j))])):
                            ok = False
                            break
                    s += ratio[(i - int(j))]
            if ok:
                o[i] = s
    return o

def ind_mcginley(closes, period):
    o = [float("nan")] * (len(closes))
    if (period < 1):
        period = 1
    prev = float("nan")
    for i in range(0, len(closes)):
            if (not math.isfinite(prev)):
                    prev = closes[i]
                    o[i] = prev
                    continue
            r = ((closes[i] / prev) if (prev != 0.0) else 1.0)
            denom = ((0.6 * period) * pow(r, 4.0))
            if (denom == 0.0):
                denom = 1.0
            prev = (prev + ((closes[i] - prev) / denom))
            o[i] = prev
    return o

def ind_median_ma(closes, period):
    o = [float("nan")] * (len(closes))
    if (period < 1):
        period = 1
    win = []
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            win.clear()
            for j in range(0, period):
                win.append(closes[(i - int(j))])
            win.sort()
            o[i] = (win[int((period // 2))] if ((period % 2) == 1) else ((win[int(((period // 2) - 1))] + win[int((period // 2))]) / 2.0))
    return o

def ind_median_price(series, period=20):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            w = c[int((i - int((period - 1)))):int((i + 1))]
            w.sort()
            o[i] = (w[int((period // 2))] if ((period % 2) == 1) else ((w[int(((period // 2) - 1))] + w[int((period // 2))]) / 2.0))
    return o

def ind_minus_di(series, period):
    return di_minus_v(series, period)

def ind_momentum(closes, period=10):
    out = [float("nan")] * (len(closes))
    for i in range(int(period), len(closes)):
        out[i] = (closes[i] - closes[(i - int(period))])
    return out

def ind_money_flow_index(series, period=14):
    tp = list(_typical(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int(period)):
                continue
            pos = 0.0
            neg = 0.0
            for j in range(0, period):
                    idx = (i - int(j))
                    mf = (tp[idx] * series[idx][4])
                    if ((idx > 0) and (tp[idx] > tp[(idx - 1)])):
                        pos += mf
                    elif ((idx > 0) and (tp[idx] < tp[(idx - 1)])):
                        neg += mf
            if (neg == 0.0):
                o[i] = 100.0
            else:
                    mr = (pos / neg)
                    o[i] = (100.0 - (100.0 / (1.0 + mr)))
    return o

def ind_money_flow_volume(series, period=1):
    tp = list(_typical(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        o[i] = (tp[i] * series[i][4])
    return o

def ind_ma_ribbon(closes):
    r = SimpleNamespace(lines=[])
    ps = [5, 10, 20, 30, 50, 100]
    for k in range(0, 6):
        r.lines.append(sma_v(closes, ps[k]))
    return r

def ind_natr(series, period=14):
    a = list(atr(series, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if (math.isfinite(a[i]) and (series[i][3] != 0.0)):
            o[i] = ((100.0 * a[i]) / series[i][3])
    return o

def ind_negative_volume_index(series, period=1):
    o = [float("nan")] * (len(series))
    acc = 1000.0
    for i in range(0, len(series)):
            if (((i > 0) and (series[i][4] < series[(i - 1)][4])) and (series[(i - 1)][3] != 0.0)):
                acc *= (series[i][3] / series[(i - 1)][3])
            o[i] = acc
    return o

def ind_normalized_roc(closes, period=12, norm=20):
    roc = [float("nan")] * (len(closes))
    for i in range(int(period), len(closes)):
        if (closes[(i - int(period))] != 0.0):
            roc[i] = ((100.0 * (closes[i] - closes[(i - int(period))])) / closes[(i - int(period))])
    sd = list(stddev_8463129b(roc, norm))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if ((math.isfinite(roc[i]) and math.isfinite(sd[i])) and (sd[i] != 0.0)):
            out[i] = (roc[i] / sd[i])
    return out

def ind_obv(series, period=1):
    o = [float("nan")] * (len(series))
    acc = 0.0
    for i in range(0, len(series)):
            if (i > 0):
                    if (series[i][3] > series[(i - 1)][3]):
                        acc += series[i][4]
                    elif (series[i][3] < series[(i - 1)][3]):
                        acc -= series[i][4]
            o[i] = acc
    return o

def ind_ppo(closes, fast=12, slow=26):
    ef = list(ema_51fe74d0(closes, fast))
    es = list(ema_51fe74d0(closes, slow))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if ((math.isfinite(ef[i]) and math.isfinite(es[i])) and (es[i] != 0.0)):
            out[i] = ((100.0 * (ef[i] - es[i])) / es[i])
    return out

def ind_psar(series, step, maxaf):
    o = [float("nan")] * (len(series))
    if (len(series) < 2):
        return o
    up = (series[1][3] > series[0][3])
    sar = (series[0][2] if up else series[0][1])
    ep = (series[0][1] if up else series[0][2])
    af = step
    o[0] = sar
    for i in range(1, len(series)):
            prev_sar = sar
            sar = (prev_sar + (af * (ep - prev_sar)))
            if up:
                    sar = min(sar, series[(i - 1)][2])
                    if (i >= 2):
                        sar = min(sar, series[(i - 2)][2])
                    if (series[i][2] < sar):
                            up = False
                            sar = ep
                            ep = series[i][2]
                            af = step
                    else:
                            if (series[i][1] > ep):
                                    ep = series[i][1]
                                    af = min((af + step), maxaf)
            else:
                    sar = max(sar, series[(i - 1)][1])
                    if (i >= 2):
                        sar = max(sar, series[(i - 2)][1])
                    if (series[i][1] > sar):
                            up = True
                            sar = ep
                            ep = series[i][1]
                            af = step
                    else:
                            if (series[i][2] < ep):
                                    ep = series[i][2]
                                    af = min((af + step), maxaf)
            o[i] = sar
    return o

def ind_parkinson_volatility(series, period=20):
    o = [float("nan")] * (len(series))
    k = (1.0 / (4.0 * math.log(2.0)))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            s = 0.0
            ok = True
            for j in range(0, period):
                    b = series[(i - int(j))]
                    if ((b[1] <= 0) or (b[2] <= 0)):
                            ok = False
                            break
                    lh = math.log((b[1] / b[2]))
                    s += (lh * lh)
            if ok:
                o[i] = ((100.0 * math.sqrt(((k * s) / period))) * math.sqrt(252.0))
    return o

def ind_percent_rank(closes, period=14):
    out = [float("nan")] * (len(closes))
    for i in range(int((period - 1)), len(closes)):
            cnt = 0
            for k in range(1, period):
                if (closes[(i - int(k))] < closes[i]):
                    cnt += 1
            out[i] = ((100.0 * cnt) / (period - 1))
    return out

def ind_percentage_volume_oscillator(series, period=14):
    v = list(_volumes(series))
    fast = list(ema_239a7b94(v, 12))
    slow = list(ema_239a7b94(v, 26))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if ((math.isfinite(fast[i]) and math.isfinite(slow[i])) and (slow[i] != 0.0)):
            o[i] = ((100.0 * (fast[i] - slow[i])) / slow[i])
    return o

def ind_percentile_rank(series, period=20):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            below = 0
            for j in range(0, period):
                if (c[(i - int(j))] < c[i]):
                    below += 1
            o[i] = ((100.0 * below) / (period - 1))
    return o

def ind_pivot_point(series):
    o = [float("nan")] * (len(series))
    for i in range(1, len(series)):
        o[i] = (((series[(i - 1)][1] + series[(i - 1)][2]) + series[(i - 1)][3]) / 3.0)
    return o

def ind_plus_di(series, period):
    return di_plus_v(series, period)

def ind_positive_volume_index(series, period=1):
    o = [float("nan")] * (len(series))
    acc = 1000.0
    for i in range(0, len(series)):
            if (((i > 0) and (series[i][4] > series[(i - 1)][4])) and (series[(i - 1)][3] != 0.0)):
                acc *= (series[i][3] / series[(i - 1)][3])
            o[i] = acc
    return o

def ind_pretty_good_oscillator(s, period=14):
    c = list(_closes(s))
    h = list(_highs(s))
    l = list(_lows(s))
    tr = [float("nan")] * (len(c))
    for i in range(1, len(c)):
        tr[i] = max((h[i] - l[i]), max(abs((h[i] - c[(i - 1)])), abs((l[i] - c[(i - 1)]))))
    m = list(sma_30e386ad(c, period))
    atr = list(ema_51fe74d0(tr, period))
    out = [float("nan")] * (len(c))
    for i in range(0, len(c)):
        if ((math.isfinite(m[i]) and math.isfinite(atr[i])) and (atr[i] != 0.0)):
            out[i] = ((c[i] - m[i]) / atr[i])
    return out

def ind_price_momentum_oscillator(closes, slow=35, fast=20):
    roc = [float("nan")] * (len(closes))
    for i in range(1, len(closes)):
        if (closes[(i - 1)] != 0.0):
            roc[i] = ((100.0 * (closes[i] - closes[(i - 1)])) / closes[(i - 1)])
    s1 = list(ema_51fe74d0(roc, slow))
    s2 = list(ema_51fe74d0(s1, fast))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if math.isfinite(s2[i]):
            out[i] = (10.0 * s2[i])
    return out

def ind_qstick(series, period):
    d = [0.0] * (len(series))
    for i in range(0, len(series)):
        d[i] = (series[i][3] - series[i][0])
    return sma_v(d, period)

def ind_rma(closes, period):
    o = [float("nan")] * (len(closes))
    if (period < 1):
        period = 1
    if (not closes):
        return o
    k = (1.0 / period)
    s = 0.0
    for i in range(0, len(closes)):
            s += closes[i]
            if ((i + 1) == int(period)):
                o[i] = (s / period)
            elif ((i + 1) > int(period)):
                o[i] = ((closes[i] * k) + (o[(i - 1)] * (1.0 - k)))
    return o

def ind_roc(closes, period=12):
    out = [float("nan")] * (len(closes))
    for i in range(int(period), len(closes)):
        if (closes[(i - int(period))] != 0.0):
            out[i] = ((100.0 * (closes[i] - closes[(i - int(period))])) / closes[(i - int(period))])
    return out

def ind_rocr(closes, period=12):
    out = [float("nan")] * (len(closes))
    for i in range(int(period), len(closes)):
        if (closes[(i - int(period))] != 0.0):
            out[i] = (closes[i] / closes[(i - int(period))])
    return out

def ind_rsi(closes, period=14):
    return rsi_series(closes, period)

def ind_rsx(closes, period=14):
    n = len(closes)
    out = [float("nan")] * (n)
    if (n < int((period + 1))):
        return out
    g = [0.0] * (n)
    l = [0.0] * (n)
    for i in range(1, n):
            d = (closes[i] - closes[(i - 1)])
            g[i] = (d if (d > 0) else 0.0)
            l[i] = ((-d) if (d < 0) else 0.0)
    ag = list(ema_51fe74d0(ema_51fe74d0(ema_51fe74d0(g, period), period), period))
    al = list(ema_51fe74d0(ema_51fe74d0(ema_51fe74d0(l, period), period), period))
    for i in range(0, n):
            if ((not math.isfinite(ag[i])) or (not math.isfinite(al[i]))):
                continue
            den = (ag[i] + al[i])
            out[i] = (50.0 if (den == 0.0) else ((100.0 * ag[i]) / den))
    return out

def ind_r_squared(series, period=14):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    sx = ((period * (period - 1)) / 2.0)
    sxx = 0.0
    for j in range(0, period):
        sxx += (float(j) * j)
    den = ((period * sxx) - (sx * sx))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            sy = 0.0
            sxy = 0.0
            for j in range(0, period):
                    y = c[((i - int((period - 1))) + int(j))]
                    sy += y
                    sxy += (j * y)
            if (den == 0.0):
                continue
            slope = (((period * sxy) - (sx * sy)) / den)
            inter = ((sy - (slope * sx)) / period)
            mean = (sy / period)
            sst = 0.0
            sse = 0.0
            for j in range(0, period):
                    y = c[((i - int((period - 1))) + int(j))]
                    fit = (inter + (slope * j))
                    sst += ((y - mean) * (y - mean))
                    sse += ((y - fit) * (y - fit))
            o[i] = ((1.0 - (sse / sst)) if (sst != 0.0) else 1.0)
    return o

def ind_rwi_high(series, period):
    atr = list(atr_v(series, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (((i + 1) < int(period)) or (not math.isfinite(atr[i]))):
                continue
            den = (atr[i] * math.sqrt(float(period)))
            o[i] = (((series[i][1] - series[((i + 1) - int(period))][2]) / den) if (den > 0.0) else 0.0)
    return o

def ind_rwi_low(series, period):
    atr = list(atr_v(series, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (((i + 1) < int(period)) or (not math.isfinite(atr[i]))):
                continue
            den = (atr[i] * math.sqrt(float(period)))
            o[i] = (((series[((i + 1) - int(period))][1] - series[i][2]) / den) if (den > 0.0) else 0.0)
    return o

def ind_rainbow_oscillator(closes, max_period=10):
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
            if (i < int((max_period - 1))):
                continue
            sum_ = 0.0
            cnt = 0
            for p in range(2, (max_period + 1)):
                    s = 0.0
                    for k in range(0, p):
                        s += closes[(i - int(k))]
                    sum_ += (s / p)
                    cnt += 1
            rb = (sum_ / cnt)
            if (rb != 0.0):
                out[i] = ((100.0 * (closes[i] - rb)) / rb)
    return out

def ind_range_expansion_index(s, period=8):
    n = len(s)
    out = [float("nan")] * (n)
    for i in range(int((period + 1)), n):
            num = 0.0
            den = 0.0
            for k in range(0, period):
                    j = (i - int(k))
                    if (j < 2):
                        continue
                    if ((s[j][1] >= s[(j - 2)][1]) or (s[j][2] <= s[(j - 2)][2])):
                            d = (s[j][3] - s[(j - 2)][3])
                            num += d
                            den += abs(d)
            out[i] = (0.0 if (den == 0.0) else ((100.0 * num) / den))
    return out

def ind_reflex(s, period=10):
    h = list(_highs(s))
    l = list(_lows(s))
    c = list(_closes(s))
    d = [float("nan")] * (len(c))
    for i in range(10, len(c)):
        d[i] = (c[i] - c[(i - 10)])
    ss = list(super_smoother(d, period))
    rng = [float("nan")] * (len(c))
    for i in range(0, len(c)):
        rng[i] = (h[i] - l[i])
    m = list(sma_30e386ad(rng, period))
    out = [float("nan")] * (len(c))
    for i in range(0, len(c)):
        if ((math.isfinite(ss[i]) and math.isfinite(m[i])) and (m[i] != 0.0)):
            out[i] = (ss[i] / m[i])
    return out

def ind_regression_channel(closes, period, mult):
    r = SimpleNamespace(upper=[], mid=[], lower=[])
    r.upper = [float("nan")] * (len(closes))
    r.mid = [float("nan")] * (len(closes))
    r.lower = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            sl = 0.0
            ic = 0.0
            v = 0.0
            rsq = 0.0
            sl, ic, v, rsq = linreg_parts(closes, i, period)
            ss = 0.0
            for j in range(0, period):
                    fit = (ic + (sl * j))
                    d = (closes[((i - int((period - 1))) + int(j))] - fit)
                    ss += (d * d)
            sd = math.sqrt((ss / period))
            r.mid[i] = v
            r.upper[i] = (v + (mult * sd))
            r.lower[i] = (v - (mult * sd))
    return r

def ind_relative_momentum_index(closes, period=20, momentum=5):
    n = len(closes)
    out = [float("nan")] * (n)
    if (n < int((period + momentum))):
        return out
    g = [0.0] * (n)
    l = [0.0] * (n)
    for i in range(int(momentum), n):
            d = (closes[i] - closes[(i - int(momentum))])
            g[i] = (d if (d > 0) else 0.0)
            l[i] = ((-d) if (d < 0) else 0.0)
    ag = list(wilder(g, period))
    al = list(wilder(l, period))
    for i in range(0, n):
            if ((not math.isfinite(ag[i])) or (not math.isfinite(al[i]))):
                continue
            den = (ag[i] + al[i])
            out[i] = (50.0 if (den == 0.0) else ((100.0 * ag[i]) / den))
    return out

def ind_relative_vigor_index(s, period=10):
    o = list(_opens(s))
    c = list(_closes(s))
    h = list(_highs(s))
    l = list(_lows(s))
    num = [float("nan")] * (len(c))
    den = [float("nan")] * (len(c))
    for i in range(0, len(c)):
            num[i] = (c[i] - o[i])
            den[i] = (h[i] - l[i])
    sn = list(sma_30e386ad(num, period))
    sd = list(sma_30e386ad(den, period))
    out = [float("nan")] * (len(c))
    for i in range(0, len(c)):
        if ((math.isfinite(sn[i]) and math.isfinite(sd[i])) and (sd[i] != 0.0)):
            out[i] = (sn[i] / sd[i])
    return out

def ind_relative_volatility_index(series, period=10):
    sd = list(stddev_7bc07ae7(_closes(series), period))
    up = [0.0] * (len(series))
    dn = [0.0] * (len(series))
    for i in range(1, len(series)):
            if (not math.isfinite(sd[i])):
                continue
            if (series[i][3] > series[(i - 1)][3]):
                up[i] = sd[i]
            elif (series[i][3] < series[(i - 1)][3]):
                dn[i] = sd[i]
    eu = list(ema_wilder(up, period))
    ed = list(ema_wilder(dn, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if ((math.isfinite(eu[i]) and math.isfinite(ed[i])) and ((eu[i] + ed[i]) != 0.0)):
            o[i] = ((100.0 * eu[i]) / (eu[i] + ed[i]))
    return o

def ind_relative_volume(series, period=20):
    v = list(_volumes(series))
    mv = list(sma_58520e20(v, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if (math.isfinite(mv[i]) and (mv[i] != 0.0)):
            o[i] = (v[i] / mv[i])
    return o

def ind_rogers_satchell_volatility(series, period=20):
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            s = 0.0
            ok = True
            for j in range(0, period):
                    b = series[(i - int(j))]
                    if ((((b[1] <= 0) or (b[2] <= 0)) or (b[0] <= 0)) or (b[3] <= 0)):
                            ok = False
                            break
                    s += ((math.log((b[1] / b[3])) * math.log((b[1] / b[0]))) + (math.log((b[2] / b[3])) * math.log((b[2] / b[0]))))
            if (ok and (s > 0)):
                o[i] = ((100.0 * math.sqrt((s / period))) * math.sqrt(252.0))
            elif ok:
                o[i] = 0.0
    return o

def ind_roofing_filter(closes, period=10, hp_period=48):
    hp = [float("nan")] * (len(closes))
    m = list(sma_30e386ad(closes, hp_period))
    for i in range(0, len(closes)):
        if math.isfinite(m[i]):
            hp[i] = (closes[i] - m[i])
    return super_smoother(hp, period)

def ind_sma(closes, period):
    return sma_v(closes, period)

def ind_smi(s, period=13):
    h = list(_highs(s))
    l = list(_lows(s))
    c = list(_closes(s))
    diff = [float("nan")] * (len(c))
    rng = [float("nan")] * (len(c))
    for i in range(0, len(c)):
            diff[i] = (c[i] - ((h[i] + l[i]) / 2.0))
            rng[i] = (h[i] - l[i])
    num = list(ema_51fe74d0(ema_51fe74d0(diff, period), period))
    den = list(ema_51fe74d0(ema_51fe74d0(rng, period), period))
    out = [float("nan")] * (len(c))
    for i in range(0, len(c)):
        if ((math.isfinite(num[i]) and math.isfinite(den[i])) and (den[i] != 0.0)):
            out[i] = ((100.0 * num[i]) / den[i])
    return out

def ind_smma(closes, period):
    return smma_v(closes, period)

def ind_ssl_channel(series, period):
    sh = list(sma_v(_highs(series), period))
    sl = list(sma_v(_lows(series), period))
    cl = list(_closes(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if (math.isfinite(sh[i]) and math.isfinite(sl[i])):
            o[i] = (sl[i] if (cl[i] > sh[i]) else sh[i])
    return o

def ind_schaff_trend_cycle(closes, fast=23, slow=50, cycle=10):
    ef = list(ema_51fe74d0(closes, fast))
    es = list(ema_51fe74d0(closes, slow))
    macd = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(ef[i]) and math.isfinite(es[i])):
            macd[i] = (ef[i] - es[i])
    st = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
            if ((i < int((cycle - 1))) or (not math.isfinite(macd[i]))):
                continue
            hi = highest(macd, i, cycle)
            lo = lowest(macd, i, cycle)
            st[i] = (50.0 if (hi == lo) else ((100.0 * (macd[i] - lo)) / (hi - lo)))
    return ema_51fe74d0(st, cycle)

def ind_senkou_span_a(series, tenkan, kijun):
    t = list(mid_v(_highs(series), _lows(series), tenkan))
    k = list(mid_v(_highs(series), _lows(series), kijun))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if (math.isfinite(t[i]) and math.isfinite(k[i])):
            o[i] = ((t[i] + k[i]) / 2.0)
    return o

def ind_senkou_span_b(series, period):
    return mid_v(_highs(series), _lows(series), period)

def ind_shannon_entropy(series, period=20):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int(period)):
                continue
            up = 0
            dn = 0
            fl = 0
            for j in range(0, period):
                    d = (c[(i - int(j))] - c[((i - int(j)) - 1)])
                    if (d > 0):
                        up += 1
                    elif (d < 0):
                        dn += 1
                    else:
                        fl += 1
            e = 0.0
            for k in range(0, 3):
                    p = ((up if (k == 0) else (dn if (k == 1) else fl)) / float(period))
                    if (p > 0):
                        e -= (p * math.log2(p))
            o[i] = e
    return o

def ind_sine_wma(closes, period):
    o = [float("nan")] * (len(closes))
    if (period < 1):
        period = 1
    ws = 0.0
    w = [0.0] * (int(period))
    pi = 3.141592653589793
    for i in range(0, period):
            w[int(i)] = math.sin(((pi * (i + 1)) / (period + 1)))
            ws += w[int(i)]
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            s = 0.0
            for j in range(0, period):
                s += (closes[((i - int((period - 1))) + int(j))] * w[int(j)])
            o[i] = (s / ws)
    return o

def ind_sine_wave(closes, dummy=0):
    n = len(closes)
    r = SimpleNamespace(sine=[], lead_sine=[])
    r.sine = [float("nan")] * (n)
    r.lead_sine = [float("nan")] * (n)
    a = 0.07
    sm = [0.0] * (n)
    cy = [0.0] * (n)
    for i in range(0, n):
            c0 = closes[i]
            c1 = (closes[(i - 1)] if (i >= 1) else c0)
            c2 = (closes[(i - 2)] if (i >= 2) else c0)
            c3 = (closes[(i - 3)] if (i >= 3) else c0)
            sm[i] = ((((c0 + (2.0 * c1)) + (2.0 * c2)) + c3) / 6.0)
            s1 = (sm[(i - 1)] if (i >= 1) else sm[i])
            s2 = (sm[(i - 2)] if (i >= 2) else sm[i])
            y1 = (cy[(i - 1)] if (i >= 1) else 0.0)
            y2 = (cy[(i - 2)] if (i >= 2) else 0.0)
            cy[i] = (((((1.0 - (a / 2.0)) * (1.0 - (a / 2.0))) * ((sm[i] - (2.0 * s1)) + s2)) + ((2.0 * (1.0 - a)) * y1)) - (((1.0 - a) * (1.0 - a)) * y2))
    for i in range(7, n):
            q = (cy[i] - cy[(i - 1)])
            mag = math.sqrt(((cy[i] * cy[i]) + (q * q)))
            if (mag == 0.0):
                continue
            r.sine[i] = (cy[i] / mag)
            r.lead_sine[i] = (q / mag)
    return r

def ind_skewness(series, period=20):
    c = list(_closes(series))
    m = list(sma_58520e20(c, period))
    sd = list(stddev_7bc07ae7(c, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if ((not math.isfinite(m[i])) or (sd[i] == 0.0)):
                continue
            s = 0.0
            for j in range(0, period):
                    z = ((c[(i - int(j))] - m[i]) / sd[i])
                    s += ((z * z) * z)
            o[i] = (s / period)
    return o

def ind_smoothed_roc(closes, period=12, smooth=25):
    roc = [float("nan")] * (len(closes))
    for i in range(int(period), len(closes)):
        if (closes[(i - int(period))] != 0.0):
            roc[i] = ((100.0 * (closes[i] - closes[(i - int(period))])) / closes[(i - int(period))])
    return ema_51fe74d0(roc, smooth)

def ind_spearman_rank(closes, period=14):
    out = [float("nan")] * (len(closes))
    for i in range(int((period - 1)), len(closes)):
            mx = 0.0
            my = 0.0
            rx = [0.0] * (int(period))
            ry = [0.0] * (int(period))
            for k in range(0, period):
                    v = closes[((i - int((period - 1))) + int(k))]
                    r = 1
                    for j in range(0, period):
                        if (closes[((i - int((period - 1))) + int(j))] < v):
                            r += 1
                    rx[int(k)] = float(r)
                    ry[int(k)] = float((k + 1))
                    mx += rx[int(k)]
                    my += ry[int(k)]
            mx /= period
            my /= period
            sxy = 0.0
            sxx = 0.0
            syy = 0.0
            for k in range(0, period):
                    sxy += ((rx[int(k)] - mx) * (ry[int(k)] - my))
                    sxx += ((rx[int(k)] - mx) * (rx[int(k)] - mx))
                    syy += ((ry[int(k)] - my) * (ry[int(k)] - my))
            out[i] = (0.0 if ((sxx == 0.0) or (syy == 0.0)) else (sxy / math.sqrt((sxx * syy))))
    return out

def ind_special_k(closes, dummy=0):
    def roc(p):
        o = [float("nan")] * (len(closes))
        for i in range(int(p), len(closes)):
            if (closes[(i - int(p))] != 0.0):
                o[i] = ((100.0 * (closes[i] - closes[(i - int(p))])) / closes[(i - int(p))])
        return o
    a = list(sma_30e386ad(roc(10), 10))
    b = list(sma_30e386ad(roc(15), 10))
    c = list(sma_30e386ad(roc(20), 10))
    d = list(sma_30e386ad(roc(30), 15))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (((math.isfinite(a[i]) and math.isfinite(b[i])) and math.isfinite(c[i])) and math.isfinite(d[i])):
            out[i] = (((a[i] + (2.0 * b[i])) + (3.0 * c[i])) + (4.0 * d[i]))
    return out

def ind_standard_error(series, period=14):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    sx = ((period * (period - 1)) / 2.0)
    sxx = 0.0
    for j in range(0, period):
        sxx += (float(j) * j)
    den = ((period * sxx) - (sx * sx))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            sy = 0.0
            sxy = 0.0
            for j in range(0, period):
                    y = c[((i - int((period - 1))) + int(j))]
                    sy += y
                    sxy += (j * y)
            if ((den == 0.0) or (period <= 2)):
                continue
            slope = (((period * sxy) - (sx * sy)) / den)
            inter = ((sy - (slope * sx)) / period)
            sse = 0.0
            for j in range(0, period):
                    y = c[((i - int((period - 1))) + int(j))]
                    d = (y - (inter + (slope * j)))
                    sse += (d * d)
            o[i] = math.sqrt((sse / (period - 2)))
    return o

def ind_standard_pivot_points(series, period=1):
    r = SimpleNamespace(pivot=[], r1=[], s1=[])
    r.pivot = [float("nan")] * (len(series))
    r.r1 = [float("nan")] * (len(series))
    r.s1 = [float("nan")] * (len(series))
    for i in range(1, len(series)):
            p = (((series[(i - 1)][1] + series[(i - 1)][2]) + series[(i - 1)][3]) / 3.0)
            r.pivot[i] = p
            r.r1[i] = ((2.0 * p) - series[(i - 1)][2])
            r.s1[i] = ((2.0 * p) - series[(i - 1)][1])
    return r

def ind_stddev(series, period=20):
    return stddev_7bc07ae7(_closes(series), period)

def ind_stoch_rsi(closes, period=14):
    rsi = list(rsi_series(closes, period))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
            if ((i < int((period - 1))) or (not math.isfinite(rsi[i]))):
                continue
            hi = highest(rsi, i, period)
            lo = lowest(rsi, i, period)
            out[i] = (50.0 if (hi == lo) else ((100.0 * (rsi[i] - lo)) / (hi - lo)))
    return out

def ind_stochastic_fast(s, period=14, smooth=3):
    h = list(_highs(s))
    l = list(_lows(s))
    c = list(_closes(s))
    r = SimpleNamespace(k=[], d=[])
    r.k = list(stoch_k(h, l, c, period))
    r.d = list(sma_30e386ad(r.k, smooth))
    return r

def ind_stochastic_full(s, period=14, smooth_k=3, smooth_d=3):
    h = list(_highs(s))
    l = list(_lows(s))
    c = list(_closes(s))
    fk = list(stoch_k(h, l, c, period))
    r = SimpleNamespace(k=[], d=[])
    r.k = list(sma_30e386ad(fk, smooth_k))
    r.d = list(sma_30e386ad(r.k, smooth_d))
    return r

def ind_stochastic_pop(s, period=14):
    h = list(_highs(s))
    l = list(_lows(s))
    c = list(_closes(s))
    k = list(stoch_k(h, l, c, period))
    out = [float("nan")] * (len(c))
    for i in range(1, len(c)):
            if ((not math.isfinite(k[i])) or (not math.isfinite(k[(i - 1)]))):
                continue
            if ((k[(i - 1)] <= 80.0) and (k[i] > 80.0)):
                out[i] = 1.0
            elif ((k[(i - 1)] >= 20.0) and (k[i] < 20.0)):
                out[i] = (-1.0)
            else:
                out[i] = 0.0
    return out

def ind_stochastic_slow(s, period=14, smooth=3):
    h = list(_highs(s))
    l = list(_lows(s))
    c = list(_closes(s))
    fk = list(stoch_k(h, l, c, period))
    r = SimpleNamespace(k=[], d=[])
    r.k = list(sma_30e386ad(fk, smooth))
    r.d = list(sma_30e386ad(r.k, smooth))
    return r

def ind_super_smoother(closes, period=10):
    return super_smoother(closes, period)

def ind_supertrend(series, period, mult):
    atr = list(atr_v(series, period))
    o = [float("nan")] * (len(series))
    if (not series):
        return o
    fup = 0.0
    fdn = 0.0
    up = True
    for i in range(0, len(series)):
            if (not math.isfinite(atr[i])):
                continue
            hl2 = ((series[i][1] + series[i][2]) / 2.0)
            upb = (hl2 + (mult * atr[i]))
            dnb = (hl2 - (mult * atr[i]))
            if ((i == 0) or (not math.isfinite(o[(i - 1)]))):
                    fup = upb
                    fdn = dnb
            else:
                    fup = (upb if ((upb < fup) or (series[(i - 1)][3] > fup)) else fup)
                    fdn = (dnb if ((dnb > fdn) or (series[(i - 1)][3] < fdn)) else fdn)
            if ((i > 0) and math.isfinite(o[(i - 1)])):
                    if (up and (series[i][3] < fdn)):
                        up = False
                    elif ((not up) and (series[i][3] > fup)):
                        up = True
            o[i] = (fdn if up else fup)
    return o

def ind_swenlin_trading_oscillator(closes, slow=35, fast=20, signal=10):
    roc = [float("nan")] * (len(closes))
    for i in range(1, len(closes)):
        if (closes[(i - 1)] != 0.0):
            roc[i] = ((100.0 * (closes[i] - closes[(i - 1)])) / closes[(i - 1)])
    s1 = list(ema_51fe74d0(roc, slow))
    s2 = list(ema_51fe74d0(s1, fast))
    pmo = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if math.isfinite(s2[i]):
            pmo[i] = (10.0 * s2[i])
    sig = list(ema_51fe74d0(pmo, signal))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(pmo[i]) and math.isfinite(sig[i])):
            out[i] = (pmo[i] - sig[i])
    return out

def ind_swing_index(series, limitMove):
    o = [float("nan")] * (len(series))
    if (limitMove <= 0.0):
        limitMove = 1.0
    for i in range(1, len(series)):
            b = series[i]
            p = series[(i - 1)]
            rnum = abs((b[1] - p[3]))
            rden = abs((b[2] - p[3]))
            rr = (b[1] - b[2])
            r = max(rnum, max(rden, rr))
            k = max(rnum, rden)
            num = (((b[3] - p[3]) + (0.5 * (b[3] - b[0]))) + (0.25 * (p[3] - p[0])))
            o[i] = ((((50.0 * num) / r) * (k / limitMove)) if (r > 0.0) else 0.0)
    return o

def ind_t3(closes, period, vf):
    e1 = list(ema_v(closes, period))
    e2 = list(ema_v(e1, period))
    e3 = list(ema_v(e2, period))
    e4 = list(ema_v(e3, period))
    e5 = list(ema_v(e4, period))
    e6 = list(ema_v(e5, period))
    c1 = (((-vf) * vf) * vf)
    c2 = (((3.0 * vf) * vf) + (((3.0 * vf) * vf) * vf))
    c3 = (((((-6.0) * vf) * vf) - (3.0 * vf)) - (((3.0 * vf) * vf) * vf))
    c4 = (((1.0 + (3.0 * vf)) + ((vf * vf) * vf)) + ((3.0 * vf) * vf))
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (((math.isfinite(e3[i]) and math.isfinite(e4[i])) and math.isfinite(e5[i])) and math.isfinite(e6[i])):
            o[i] = ((((c1 * e6[i]) + (c2 * e5[i])) + (c3 * e4[i])) + (c4 * e3[i]))
    return o

def ind_td_sequential(closes, dummy=0):
    out = [float("nan")] * (len(closes))
    count = 0
    for i in range(0, len(closes)):
            if (i < 4):
                    out[i] = 0.0
                    continue
            if (closes[i] < closes[(i - 4)]):
                count = ((count + 1) if (count > 0) else 1)
            elif (closes[i] > closes[(i - 4)]):
                count = ((count - 1) if (count < 0) else (-1))
            else:
                count = 0
            if (count > 9):
                count = 9
            if (count < (-9)):
                count = (-9)
            out[i] = float(count)
    return out

def ind_tema(closes, period):
    e1 = list(ema_v(closes, period))
    e2 = list(ema_v(e1, period))
    e3 = list(ema_v(e2, period))
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if ((math.isfinite(e1[i]) and math.isfinite(e2[i])) and math.isfinite(e3[i])):
            o[i] = (((3.0 * e1[i]) - (3.0 * e2[i])) + e3[i])
    return o

def ind_trima(closes, period):
    return sma_v(sma_v(closes, period), period)

def ind_trix(closes, period):
    e3 = list(ema_v(ema_v(ema_v(closes, period), period), period))
    o = [float("nan")] * (len(closes))
    for i in range(1, len(closes)):
        if ((math.isfinite(e3[i]) and math.isfinite(e3[(i - 1)])) and (e3[(i - 1)] != 0.0)):
            o[i] = ((100.0 * (e3[i] - e3[(i - 1)])) / e3[(i - 1)])
    return o

def ind_tsf(closes, period):
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            sl = 0.0
            ic = 0.0
            v = 0.0
            r = 0.0
            sl, ic, v, r = linreg_parts(closes, i, period)
            o[i] = (ic + (sl * period))
    return o

def ind_tsi(closes, long_period=25, short_period=13):
    mom = [float("nan")] * (len(closes))
    absmom = [float("nan")] * (len(closes))
    for i in range(1, len(closes)):
            mom[i] = (closes[i] - closes[(i - 1)])
            absmom[i] = abs(mom[i])
    num = list(ema_51fe74d0(ema_51fe74d0(mom, long_period), short_period))
    den = list(ema_51fe74d0(ema_51fe74d0(absmom, long_period), short_period))
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if ((math.isfinite(num[i]) and math.isfinite(den[i])) and (den[i] != 0.0)):
            out[i] = ((100.0 * num[i]) / den[i])
    return out

def ind_tsma(closes, period):
    return ema_v(ema_v(ema_v(closes, period), period), period)

def ind_ttm_squeeze(series, period=20, mult=2.0):
    c = list(_closes(series))
    m = list(sma_58520e20(c, period))
    sd = list(stddev_7bc07ae7(c, period))
    a = list(atr(series, period))
    r = SimpleNamespace(squeeze=[], ratio=[])
    r.squeeze = [float("nan")] * (len(series))
    r.ratio = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if ((not math.isfinite(m[i])) or (not math.isfinite(a[i]))):
                continue
            bbw = ((2.0 * mult) * sd[i])
            kcw = ((2.0 * 1.5) * a[i])
            r.ratio[i] = ((bbw / kcw) if (kcw != 0.0) else float("nan"))
            r.squeeze[i] = (1.0 if (bbw < kcw) else 0.0)
    return r

def ind_tenkan_sen(series, period):
    return mid_v(_highs(series), _lows(series), period)

def ind_trend_flex(closes, period=10):
    d = [float("nan")] * (len(closes))
    for i in range(10, len(closes)):
        d[i] = (closes[i] - closes[(i - 10)])
    return super_smoother(d, period)

def ind_trend_intensity(closes, period):
    sma = list(sma_v(closes, period))
    o = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            pos = 0.0
            neg = 0.0
            for j in range(0, period):
                    d = (closes[(i - int(j))] - sma[i])
                    if (d > 0.0):
                        pos += d
                    else:
                        neg -= d
            o[i] = (((100.0 * pos) / (pos + neg)) if ((pos + neg) > 0.0) else 50.0)
    return o

def ind_true_range(series, period=1):
    return tr(series)

def ind_twiggs_money_flow(series, period=21):
    th = [0.0] * (len(series))
    tl = [0.0] * (len(series))
    for i in range(0, len(series)):
            th[i] = series[i][1]
            tl[i] = series[i][2]
            if (i > 0):
                    th[i] = max(th[i], series[(i - 1)][3])
                    tl[i] = min(tl[i], series[(i - 1)][3])
    adv = [0.0] * (len(series))
    vol = [0.0] * (len(series))
    for i in range(0, len(series)):
            range_ = (th[i] - tl[i])
            clv = ((((series[i][3] - tl[i]) - (th[i] - series[i][3])) / range_) if (range_ != 0.0) else 0.0)
            adv[i] = (clv * series[i][4])
            vol[i] = series[i][4]
    sa = list(ema_239a7b94(adv, period))
    sv = list(ema_239a7b94(vol, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if ((math.isfinite(sa[i]) and math.isfinite(sv[i])) and (sv[i] != 0.0)):
            o[i] = (sa[i] / sv[i])
    return o

def ind_typical_price(series, period=1):
    return _typical(series)

def ind_ut_bot(series, period, mult):
    atr = list(atr_v(series, period))
    o = [float("nan")] * (len(series))
    if (not series):
        return o
    stop = 0.0
    have = False
    for i in range(0, len(series)):
            if (not math.isfinite(atr[i])):
                continue
            c = series[i][3]
            if (not have):
                    stop = (c - (mult * atr[i]))
                    have = True
            else:
                    prev = stop
                    if ((c > prev) and ((i < 2) or (series[(i - 1)][3] > prev))):
                        stop = max(prev, (c - (mult * atr[i])))
                    elif ((c < prev) and ((i < 2) or (series[(i - 1)][3] < prev))):
                        stop = min(prev, (c + (mult * atr[i])))
                    else:
                        stop = prev
            o[i] = stop
    return o

def ind_ulcer_index(series, period=14):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int((period - 1))):
                continue
            mx = c[i]
            for j in range(1, period):
                mx = max(mx, c[(i - int(j))])
            s = 0.0
            for j in range(0, period):
                    dd = ((100.0 * (c[(i - int(j))] - mx)) / mx)
                    s += (dd * dd)
            o[i] = math.sqrt((s / period))
    return o

def ind_ultimate_oscillator(s, p1=7, p2=14, p3=28):
    n = len(s)
    out = [float("nan")] * (n)
    bp = [0.0] * (n)
    tr = [0.0] * (n)
    for i in range(1, n):
            lo = min(s[i][2], s[(i - 1)][3])
            hi = max(s[i][1], s[(i - 1)][3])
            bp[i] = (s[i][3] - lo)
            tr[i] = (hi - lo)
    def avg(p, i):
        sb = 0.0
        st = 0.0
        for k in range(0, p):
                sb += bp[(i - int(k))]
                st += tr[(i - int(k))]
        return (0.0 if (st == 0.0) else (sb / st))
    for i in range(int(p3), n):
        out[i] = ((100.0 * (((4.0 * avg(p1, i)) + (2.0 * avg(p2, i))) + avg(p3, i))) / 7.0)
    return out

def ind_up_down_ratio(series, period=14):
    c = list(_closes(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if (i < int(period)):
                continue
            up = 0
            dn = 0
            for j in range(0, period):
                    if (c[(i - int(j))] > c[((i - int(j)) - 1)]):
                        up += 1
                    elif (c[(i - int(j))] < c[((i - int(j)) - 1)]):
                        dn += 1
            o[i] = ((float(up) / dn) if (dn != 0) else float(up))
    return o

def ind_up_down_volume_ratio(series, period=14):
    up = [0.0] * (len(series))
    dn = [0.0] * (len(series))
    for i in range(0, len(series)):
            if ((i > 0) and (series[i][3] > series[(i - 1)][3])):
                up[i] = series[i][4]
            elif ((i > 0) and (series[i][3] < series[(i - 1)][3])):
                dn[i] = series[i][4]
    su = list(sma_58520e20(up, period))
    sd = list(sma_58520e20(dn, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if ((math.isfinite(su[i]) and math.isfinite(sd[i])) and (sd[i] != 0.0)):
            o[i] = (su[i] / sd[i])
    return o

def ind_vhf(series, period):
    cl = list(_closes(series))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            if ((i + 1) < int(period)):
                continue
            range_ = (highest_v(cl, i, period) - lowest_v(cl, i, period))
            sum_ = 0.0
            for j in range(0, period):
                    k = (i - int(j))
                    if (k > 0):
                        sum_ += abs((cl[k] - cl[(k - 1)]))
            o[i] = ((range_ / sum_) if (sum_ > 0.0) else 0.0)
    return o

def ind_vidya(closes, period):
    o = [float("nan")] * (len(closes))
    if (period < 1):
        period = 1
    prev = float("nan")
    for i in range(0, len(closes)):
            if ((i + 1) < int(period)):
                continue
            up = 0.0
            dn = 0.0
            for j in range((((i + 1) - int(period)) + 1), (i + 1)):
                    d = (closes[j] - closes[(j - 1)])
                    if (d > 0.0):
                        up += d
                    else:
                        dn -= d
            cmo = (((100.0 * (up - dn)) / (up + dn)) if ((up + dn) > 0.0) else 0.0)
            alpha = (((2.0 / (period + 1.0)) * abs(cmo)) / 100.0)
            if (not math.isfinite(prev)):
                    prev = closes[i]
                    o[i] = prev
                    continue
            prev = (prev + (alpha * (closes[i] - prev)))
            o[i] = prev
    return o

def ind_vwap(series, period=1):
    tp = list(_typical(series))
    o = [float("nan")] * (len(series))
    pv = 0.0
    vv = 0.0
    for i in range(0, len(series)):
            pv += (tp[i] * series[i][4])
            vv += series[i][4]
            if (vv != 0.0):
                o[i] = (pv / vv)
    return o

def ind_vwap_bands(series, period=1, mult=1.0):
    tp = list(_typical(series))
    r = SimpleNamespace(upper=[], vwap=[], lower=[])
    r.upper = [float("nan")] * (len(series))
    r.vwap = [float("nan")] * (len(series))
    r.lower = [float("nan")] * (len(series))
    pv = 0.0
    vv = 0.0
    pv2 = 0.0
    for i in range(0, len(series)):
            pv += (tp[i] * series[i][4])
            vv += series[i][4]
            pv2 += ((tp[i] * tp[i]) * series[i][4])
            if (vv == 0.0):
                continue
            mean = (pv / vv)
            var = ((pv2 / vv) - (mean * mean))
            sd = math.sqrt((var if (var > 0) else 0.0))
            r.vwap[i] = mean
            r.upper[i] = (mean + (mult * sd))
            r.lower[i] = (mean - (mult * sd))
    return r

def ind_vwema(series, period):
    cv = [0.0] * (len(series))
    vol = list(_volumes(series))
    for i in range(0, len(series)):
        cv[i] = (series[i][3] * series[i][4])
    num = list(ema_v(cv, period))
    den = list(ema_v(vol, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if ((math.isfinite(num[i]) and math.isfinite(den[i])) and (den[i] != 0.0)):
            o[i] = (num[i] / den[i])
    return o

def ind_vwma(series, period):
    o = [float("nan")] * (len(series))
    if (period < 1):
        period = 1
    for i in range(0, len(series)):
            if ((i + 1) < int(period)):
                continue
            num = 0.0
            den = 0.0
            for j in range(0, period):
                    num += (series[(i - int(j))][3] * series[(i - int(j))][4])
                    den += series[(i - int(j))][4]
            o[i] = ((num / den) if (den > 0.0) else float("nan"))
    return o

def ind_variance(series, period=20):
    sd = list(stddev_7bc07ae7(_closes(series), period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if math.isfinite(sd[i]):
            o[i] = (sd[i] * sd[i])
    return o

def ind_volatility_ratio(series, period=14):
    t = list(tr(series))
    mt = list(sma_58520e20(t, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if ((math.isfinite(t[i]) and math.isfinite(mt[i])) and (mt[i] != 0.0)):
            o[i] = (t[i] / mt[i])
    return o

def ind_volatility_stop(series, period=14, mult=3.0):
    a = list(atr(series, period))
    o = [float("nan")] * (len(series))
    stop = float("nan")
    is_long = True
    for i in range(0, len(series)):
            if (not math.isfinite(a[i])):
                continue
            if (not math.isfinite(stop)):
                    stop = (series[i][3] - (mult * a[i]))
                    is_long = True
                    o[i] = stop
                    continue
            if is_long:
                    stop = max(stop, (series[i][3] - (mult * a[i])))
                    if (series[i][3] < stop):
                            is_long = False
                            stop = (series[i][3] + (mult * a[i]))
            else:
                    stop = min(stop, (series[i][3] + (mult * a[i])))
                    if (series[i][3] > stop):
                            is_long = True
                            stop = (series[i][3] - (mult * a[i]))
            o[i] = stop
    return o

def ind_volume_average(series, period=20):
    return sma_58520e20(_volumes(series), period)

def ind_volume_delta(series, period=1):
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            range_ = (series[i][1] - series[i][2])
            clv = ((((series[i][3] - series[i][2]) - (series[i][1] - series[i][3])) / range_) if (range_ != 0.0) else 0.0)
            o[i] = (clv * series[i][4])
    return o

def ind_volume_oscillator(series, period=14):
    v = list(_volumes(series))
    fast = list(ema_239a7b94(v, 5))
    slow = list(ema_239a7b94(v, 10))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if ((math.isfinite(fast[i]) and math.isfinite(slow[i])) and (slow[i] != 0.0)):
            o[i] = ((100.0 * (fast[i] - slow[i])) / slow[i])
    return o

def ind_volume_price_trend(series, period=1):
    o = [float("nan")] * (len(series))
    acc = 0.0
    for i in range(0, len(series)):
            if ((i > 0) and (series[(i - 1)][3] != 0.0)):
                acc += ((series[i][4] * (series[i][3] - series[(i - 1)][3])) / series[(i - 1)][3])
            o[i] = acc
    return o

def ind_volume_rate_of_change(series, period=14):
    v = list(_volumes(series))
    o = [float("nan")] * (len(series))
    for i in range(int(period), len(series)):
        if (v[(i - int(period))] != 0.0):
            o[i] = ((100.0 * (v[i] - v[(i - int(period))])) / v[(i - int(period))])
    return o

def ind_volume_weighted_moving_average(series, period=20):
    c = list(_closes(series))
    v = list(_volumes(series))
    cv = [0.0] * (len(series))
    for i in range(0, len(series)):
        cv[i] = (c[i] * v[i])
    sc = list(sma_58520e20(cv, period))
    sv = list(sma_58520e20(v, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if (math.isfinite(sc[i]) and (sv[i] != 0.0)):
            o[i] = (sc[i] / sv[i])
    return o

def ind_volume_zone_oscillator(series, period=14):
    r = [0.0] * (len(series))
    vp = [0.0] * (len(series))
    vn = [0.0] * (len(series))
    for i in range(0, len(series)):
            if ((i > 0) and (series[i][3] > series[(i - 1)][3])):
                r[i] = 1.0
            elif ((i > 0) and (series[i][3] < series[(i - 1)][3])):
                r[i] = (-1.0)
            v = series[i][4]
            if (r[i] > 0):
                vp[i] = v
            elif (r[i] < 0):
                vn[i] = v
    svp = list(ema_239a7b94(vp, period))
    svn = list(ema_239a7b94(vn, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
            tot = (svp[i] + svn[i])
            if ((math.isfinite(svp[i]) and math.isfinite(svn[i])) and (tot != 0.0)):
                o[i] = ((100.0 * (svp[i] - svn[i])) / tot)
    return o

def ind_vortex(series, period):
    r = SimpleNamespace(plus=[], minus=[])
    r.plus = [float("nan")] * (len(series))
    r.minus = [float("nan")] * (len(series))
    if (period < 1):
        period = 1
    tr = list(tr_v(series))
    for i in range(0, len(series)):
            if (i < int(period)):
                continue
            vmp = 0.0
            vmm = 0.0
            trs = 0.0
            for j in range(0, period):
                    k = (i - int(j))
                    vmp += abs((series[k][1] - series[(k - 1)][2]))
                    vmm += abs((series[k][2] - series[(k - 1)][1]))
                    trs += tr[k]
            if (trs > 0.0):
                    r.plus[i] = (vmp / trs)
                    r.minus[i] = (vmm / trs)
    return r

def ind_wma(closes, period):
    return wma_v(closes, period)

def ind_wave_trend(s, esa=10, d=21):
    tp = list(_typical(s))
    esa_v = list(ema_51fe74d0(tp, esa))
    dev = [float("nan")] * (len(tp))
    for i in range(0, len(tp)):
        if math.isfinite(esa_v[i]):
            dev[i] = abs((tp[i] - esa_v[i]))
    dv = list(ema_51fe74d0(dev, esa))
    ci = [float("nan")] * (len(tp))
    for i in range(0, len(tp)):
        if ((math.isfinite(esa_v[i]) and math.isfinite(dv[i])) and (dv[i] != 0.0)):
            ci[i] = ((tp[i] - esa_v[i]) / (0.015 * dv[i]))
    return ema_51fe74d0(ci, d)

def ind_weighted_close(series, period=1):
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        o[i] = (((series[i][1] + series[i][2]) + (2.0 * series[i][3])) / 4.0)
    return o

def ind_wilder_volatility_system(series, period=14, mult=3.0):
    a = list(atr(series, period))
    o = [float("nan")] * (len(series))
    stop = float("nan")
    is_long = True
    for i in range(0, len(series)):
            if (not math.isfinite(a[i])):
                continue
            if (not math.isfinite(stop)):
                    stop = (series[i][1] - (mult * a[i]))
                    is_long = True
                    o[i] = stop
                    continue
            if is_long:
                    cand = (series[i][1] - (mult * a[i]))
                    stop = max(stop, cand)
                    if (series[i][3] < stop):
                            is_long = False
                            stop = (series[i][2] + (mult * a[i]))
            else:
                    cand = (series[i][2] + (mult * a[i]))
                    stop = min(stop, cand)
                    if (series[i][3] > stop):
                            is_long = True
                            stop = (series[i][1] - (mult * a[i]))
            o[i] = stop
    return o

def ind_wilders_ma(closes, period):
    return smma_v(closes, period)

def ind_williams_ad(s, dummy=0):
    n = len(s)
    out = [float("nan")] * (n)
    run = 0.0
    for i in range(0, n):
            if (i == 0):
                    out[i] = 0.0
                    continue
            C = s[i][3]
            C1 = s[(i - 1)][3]
            H = s[i][1]
            L = s[i][2]
            if (C > C1):
                run += (C - min(L, C1))
            elif (C < C1):
                run -= (max(H, C1) - C)
            out[i] = run
    return out

def ind_williams_r(s, period=14):
    h = list(_highs(s))
    l = list(_lows(s))
    c = list(_closes(s))
    out = [float("nan")] * (len(c))
    for i in range(0, len(c)):
            if (i < int((period - 1))):
                continue
            hi = highest(h, i, period)
            lo = lowest(l, i, period)
            out[i] = (0.0 if (hi == lo) else (((-100.0) * (hi - c[i])) / (hi - lo)))
    return out

def ind_woodie_pivot_points(series, period=1):
    r = SimpleNamespace(pivot=[], r1=[], s1=[])
    r.pivot = [float("nan")] * (len(series))
    r.r1 = [float("nan")] * (len(series))
    r.s1 = [float("nan")] * (len(series))
    for i in range(1, len(series)):
            p = (((series[(i - 1)][1] + series[(i - 1)][2]) + (2.0 * series[(i - 1)][3])) / 4.0)
            r.pivot[i] = p
            r.r1[i] = ((2.0 * p) - series[(i - 1)][2])
            r.s1[i] = ((2.0 * p) - series[(i - 1)][1])
    return r

def ind_yang_zhang_volatility(series, period=20):
    c = list(_closes(series))
    o = list(_opens(series))
    lr_oc = [float("nan")] * (len(series))
    lr_co = [float("nan")] * (len(series))
    for i in range(1, len(series)):
            if ((o[i] > 0) and (c[(i - 1)] > 0)):
                lr_oc[i] = math.log((o[i] / c[(i - 1)]))
            if ((c[i] > 0) and (o[i] > 0)):
                lr_co[i] = math.log((c[i] / o[i]))
    out = [float("nan")] * (len(series))
    k = (0.34 / (1.34 + ((period + 1.0) / (period - 1.0))))
    for i in range(0, len(series)):
            if (i < int(period)):
                continue
            so = 0.0
            sc = 0.0
            mo = 0.0
            mc = 0.0
            n = 0
            for j in range(0, period):
                    idx = (i - int(j))
                    if ((not math.isfinite(lr_oc[idx])) or (not math.isfinite(lr_co[idx]))):
                        continue
                    mo += lr_oc[idx]
                    mc += lr_co[idx]
                    n += 1
            if (n < period):
                continue
            mo /= n
            mc /= n
            for j in range(0, period):
                    idx = (i - int(j))
                    so += ((lr_oc[idx] - mo) * (lr_oc[idx] - mo))
                    sc += ((lr_co[idx] - mc) * (lr_co[idx] - mc))
            rs = 0.0
            ok = True
            for j in range(0, period):
                    b = series[(i - int(j))]
                    if ((((b[1] <= 0) or (b[2] <= 0)) or (b[0] <= 0)) or (b[3] <= 0)):
                            ok = False
                            break
                    rs += ((math.log((b[1] / b[3])) * math.log((b[1] / b[0]))) + (math.log((b[2] / b[3])) * math.log((b[2] / b[0]))))
            if (not ok):
                continue
            var = (((so / (period - 1)) + ((k * sc) / (period - 1))) + (((1.0 - k) * rs) / period))
            out[i] = (((100.0 * math.sqrt(var)) * math.sqrt(252.0)) if (var > 0) else 0.0)
    return out

def ind_zlema(closes, period):
    lag = ((period - 1) // 2)
    z = [0.0] * (len(closes))
    for i in range(0, len(closes)):
            prev = (closes[(i - int(lag))] if (i >= int(lag)) else closes[0])
            z[i] = (closes[i] + (closes[i] - prev))
    return ema_v(z, period)

def ind_z_score(series, period=20):
    c = list(_closes(series))
    m = list(sma_58520e20(c, period))
    sd = list(stddev_7bc07ae7(c, period))
    o = [float("nan")] * (len(series))
    for i in range(0, len(series)):
        if (math.isfinite(m[i]) and (sd[i] != 0.0)):
            o[i] = ((c[i] - m[i]) / sd[i])
    return o

def ind_zero_lag_macd(closes, fast=12, slow=26, signal=9):
    def zlema(v, p):
        lag = ((p - 1) // 2)
        adj = [float("nan")] * (len(v))
        for i in range(0, len(v)):
                if (not math.isfinite(v[i])):
                    continue
                adj[i] = ((v[i] + (v[i] - v[(i - int(lag))])) if ((i >= int(lag)) and math.isfinite(v[(i - int(lag))])) else v[i])
        return ema_51fe74d0(adj, p)
    ef = zlema(closes, fast)
    es = zlema(closes, slow)
    out = [float("nan")] * (len(closes))
    for i in range(0, len(closes)):
        if (math.isfinite(ef[i]) and math.isfinite(es[i])):
            out[i] = (ef[i] - es[i])
    return out

def ind_zigzag(series, deviation):
    o = [float("nan")] * (len(series))
    if (not series):
        return o
    last_pivot = series[0][3]
    last_idx = 0
    dir = 0
    ext_high = series[0][1]
    ext_low = series[0][2]
    ext_idx = 0
    for i in range(1, len(series)):
            thr = ((last_pivot * deviation) / 100.0)
            if ((dir >= 0) and (series[i][1] > ext_high)):
                    ext_high = series[i][1]
                    ext_idx = i
            if ((dir <= 0) and (series[i][2] < ext_low)):
                    ext_low = series[i][2]
                    ext_idx = i
            if (dir == 0):
                    if (series[i][1] >= (last_pivot + thr)):
                            dir = 1
                            ext_high = series[i][1]
                            ext_idx = i
                    elif (series[i][2] <= (last_pivot - thr)):
                            dir = (-1)
                            ext_low = series[i][2]
                            ext_idx = i
            elif ((dir == 1) and (series[i][2] <= (ext_high - ((ext_high * deviation) / 100.0)))):
                    o[ext_idx] = ext_high
                    last_pivot = ext_high
                    last_idx = ext_idx
                    dir = (-1)
                    ext_low = series[i][2]
                    ext_idx = i
            elif ((dir == (-1)) and (series[i][1] >= (ext_low + ((ext_low * deviation) / 100.0)))):
                    o[ext_idx] = ext_low
                    last_pivot = ext_low
                    last_idx = ext_idx
                    dir = 1
                    ext_high = series[i][1]
                    ext_idx = i
    if (dir == 1):
        o[ext_idx] = ext_high
    elif (dir == (-1)):
        o[ext_idx] = ext_low
    return o

# --- registry ---
INDICATOR_INFO = {
    'IndADX': {"func": 'ind_adx', "series": 'bars', "params": [14], "lines": [None]},
    'IndADXR': {"func": 'ind_adxr', "series": 'bars', "params": [14], "lines": [None]},
    'IndALMA': {"func": 'ind_alma', "series": 'closes', "params": [9, 0.85, 6.0], "lines": [None]},
    'IndAPO': {"func": 'ind_apo', "series": 'closes', "params": [12, 26], "lines": [None]},
    'IndATR': {"func": 'ind_atr', "series": 'bars', "params": [14], "lines": [None]},
    'IndAcceleratorOscillator': {"func": 'ind_accelerator_oscillator', "series": 'bars', "params": [5, 34, 5], "lines": [None]},
    'IndAccumulationDistributionLine': {"func": 'ind_accumulation_distribution_line', "series": 'bars', "params": [1], "lines": [None]},
    'IndAccumulativeSwingIndex': {"func": 'ind_accumulative_swing_index', "series": 'bars', "params": [1.0], "lines": [None]},
    'IndAdaptiveCyberCycle': {"func": 'ind_adaptive_cyber_cycle', "series": 'closes', "params": [], "lines": [None]},
    'IndAdaptiveRSI': {"func": 'ind_adaptive_rsi', "series": 'closes', "params": [14], "lines": [None]},
    'IndAlligatorJaw': {"func": 'ind_alligator_jaw', "series": 'closes', "params": [13, 8], "lines": [None]},
    'IndAlligatorLips': {"func": 'ind_alligator_lips', "series": 'closes', "params": [5, 3], "lines": [None]},
    'IndAlligatorTeeth': {"func": 'ind_alligator_teeth', "series": 'closes', "params": [8, 5], "lines": [None]},
    'IndAnchoredVWAP': {"func": 'ind_anchored_vwap', "series": 'bars', "params": [50], "lines": [None]},
    'IndAroonDown': {"func": 'ind_aroon_down', "series": 'bars', "params": [14], "lines": [None]},
    'IndAroonOscillator': {"func": 'ind_aroon_osc', "series": 'bars', "params": [14], "lines": [None]},
    'IndAroonUp': {"func": 'ind_aroon_up', "series": 'bars', "params": [14], "lines": [None]},
    'IndAutocorrelation': {"func": 'ind_autocorrelation', "series": 'bars', "params": [20], "lines": [None]},
    'IndAwesomeOscillator': {"func": 'ind_awesome_oscillator', "series": 'bars', "params": [5, 34], "lines": [None]},
    'IndBalanceOfPower': {"func": 'ind_balance_of_power', "series": 'bars', "params": [14], "lines": [None]},
    'IndBearPower': {"func": 'ind_bear_power', "series": 'bars', "params": [13], "lines": [None]},
    'IndBollingerBands': {"func": 'ind_bollinger_bands', "series": 'bars', "params": [20, 2.0], "lines": [('field', 'upper'), ('field', 'middle'), ('field', 'lower')]},
    'IndBollingerBandwidth': {"func": 'ind_bollinger_bandwidth', "series": 'bars', "params": [20, 2.0], "lines": [None]},
    'IndBollingerPercentB': {"func": 'ind_bollinger_percent_b', "series": 'bars', "params": [20, 2.0], "lines": [None]},
    'IndBullPower': {"func": 'ind_bull_power', "series": 'bars', "params": [13], "lines": [None]},
    'IndCCI': {"func": 'ind_cci', "series": 'bars', "params": [20], "lines": [None]},
    'IndCamarillaPivotPoints': {"func": 'ind_camarilla_pivot_points', "series": 'bars', "params": [1], "lines": [('field', 'pivot'), ('field', 'r1'), ('field', 's1')]},
    'IndCenterOfGravity': {"func": 'ind_center_of_gravity', "series": 'closes', "params": [10], "lines": [None]},
    'IndChaikinMoneyFlow': {"func": 'ind_chaikin_money_flow', "series": 'bars', "params": [20], "lines": [None]},
    'IndChaikinOscillator': {"func": 'ind_chaikin_oscillator', "series": 'bars', "params": [14], "lines": [None]},
    'IndChaikinVolatility': {"func": 'ind_chaikin_volatility', "series": 'bars', "params": [10], "lines": [None]},
    'IndChandeForecastOscillator': {"func": 'ind_chande_forecast_oscillator', "series": 'closes', "params": [5], "lines": [None]},
    'IndChandeKrollStop': {"func": 'ind_chande_kroll_stop', "series": 'bars', "params": [10, 1.0], "lines": [None]},
    'IndChandeMomentumOscillator': {"func": 'ind_chande_momentum_oscillator', "series": 'closes', "params": [20], "lines": [None]},
    'IndChandelierExit': {"func": 'ind_chandelier_exit', "series": 'bars', "params": [22, 3.0], "lines": [('field', 'long_exit'), ('field', 'short_exit')]},
    'IndChandelierExitLong': {"func": 'ind_chandelier_long', "series": 'bars', "params": [22, 3.0], "lines": [None]},
    'IndChandelierExitShort': {"func": 'ind_chandelier_short', "series": 'bars', "params": [22, 3.0], "lines": [None]},
    'IndChikouSpan': {"func": 'ind_chikou_span', "series": 'closes', "params": [26], "lines": [None]},
    'IndChoppinessIndex': {"func": 'ind_choppiness_index', "series": 'bars', "params": [14], "lines": [None]},
    'IndCloseVolatility': {"func": 'ind_close_volatility', "series": 'bars', "params": [20], "lines": [None]},
    'IndConnorsRSI': {"func": 'ind_connors_rsi', "series": 'bars', "params": [], "lines": [None]},
    'IndCoppockCurve': {"func": 'ind_coppock_curve', "series": 'closes', "params": [14, 11, 10], "lines": [None]},
    'IndCorrelation': {"func": 'ind_correlation', "series": 'bars', "params": [20], "lines": [None]},
    'IndCorrelationCoefficient': {"func": 'ind_correlation_coefficient', "series": 'closes', "params": [14], "lines": [None]},
    'IndCovariance': {"func": 'ind_covariance', "series": 'bars', "params": [20], "lines": [None]},
    'IndCumulativeVolumeDelta': {"func": 'ind_cumulative_volume_delta', "series": 'bars', "params": [1], "lines": [None]},
    'IndCutlerRSI': {"func": 'ind_cutler_rsi', "series": 'closes', "params": [14], "lines": [None]},
    'IndCyberCycle': {"func": 'ind_cyber_cycle', "series": 'closes', "params": [], "lines": [None]},
    'IndDEMA': {"func": 'ind_dema', "series": 'closes', "params": [14], "lines": [None]},
    'IndDPO': {"func": 'ind_dpo', "series": 'closes', "params": [20], "lines": [None]},
    'IndDSS': {"func": 'ind_dss', "series": 'bars', "params": [10, 3], "lines": [None]},
    'IndDX': {"func": 'ind_dx', "series": 'bars', "params": [14], "lines": [None]},
    'IndDeMarker': {"func": 'ind_demarker', "series": 'bars', "params": [14], "lines": [None]},
    'IndDecycler': {"func": 'ind_decycler', "series": 'closes', "params": [10], "lines": [None]},
    'IndDemandIndex': {"func": 'ind_demand_index', "series": 'bars', "params": [14], "lines": [None]},
    'IndDetrendedPriceOscillator': {"func": 'ind_detrended_price_oscillator', "series": 'closes', "params": [20], "lines": [None]},
    'IndDisparityIndex': {"func": 'ind_disparity_index', "series": 'closes', "params": [20], "lines": [None]},
    'IndDominantCycle': {"func": 'ind_dominant_cycle', "series": 'closes', "params": [], "lines": [None]},
    'IndDominantCyclePeriod': {"func": 'ind_dominant_cycle_period', "series": 'bars', "params": [50], "lines": [None]},
    'IndDonchianChannels': {"func": 'ind_donchian_channels', "series": 'bars', "params": [20], "lines": [('field', 'upper'), ('field', 'middle'), ('field', 'lower')]},
    'IndDonchianLower': {"func": 'ind_donchian_lower', "series": 'bars', "params": [20], "lines": [None]},
    'IndDonchianMiddle': {"func": 'ind_donchian_middle', "series": 'bars', "params": [20], "lines": [None]},
    'IndDonchianUpper': {"func": 'ind_donchian_upper', "series": 'bars', "params": [20], "lines": [None]},
    'IndDoubleStochastic': {"func": 'ind_double_stochastic', "series": 'bars', "params": [14, 5, 3], "lines": [None]},
    'IndDynamicMomentumIndex': {"func": 'ind_dynamic_momentum_index', "series": 'closes', "params": [14], "lines": [None]},
    'IndEMA': {"func": 'ind_ema', "series": 'closes', "params": [14], "lines": [None]},
    'IndEaseOfMovement': {"func": 'ind_ease_of_movement', "series": 'bars', "params": [14], "lines": [None]},
    'IndEfficiencyRatio': {"func": 'ind_efficiency_ratio', "series": 'bars', "params": [10], "lines": [None]},
    'IndEhlersDecycler': {"func": 'ind_ehlers_decycler', "series": 'closes', "params": [10], "lines": [None]},
    'IndEhlersSmoothedRSI': {"func": 'ind_ehlers_smoothed_rsi', "series": 'closes', "params": [14], "lines": [None]},
    'IndEhlersSuperSmoother': {"func": 'ind_ehlers_super_smoother', "series": 'closes', "params": [10], "lines": [None]},
    'IndEhlersTrendline': {"func": 'ind_ehlers_trendline', "series": 'closes', "params": [0.07], "lines": [None]},
    'IndElderForceIndex': {"func": 'ind_elder_force_index', "series": 'bars', "params": [13], "lines": [None]},
    'IndElderImpulse': {"func": 'ind_elder_impulse', "series": 'bars', "params": [13, 12, 26], "lines": [None]},
    'IndElderRayBear': {"func": 'ind_elder_ray_bear', "series": 'bars', "params": [13], "lines": [None]},
    'IndElderRayBull': {"func": 'ind_elder_ray_bull', "series": 'bars', "params": [13], "lines": [None]},
    'IndElderSafeZone': {"func": 'ind_elder_safe_zone', "series": 'bars', "params": [10, 2.0], "lines": [None]},
    'IndErgodicOscillator': {"func": 'ind_ergodic_oscillator', "series": 'closes', "params": [5, 3], "lines": [None]},
    'IndEvenBetterSineWave': {"func": 'ind_even_better_sinewave', "series": 'closes', "params": [10, 48], "lines": [('field', 'sine'), ('field', 'lead_sine')]},
    'IndFAMA': {"func": 'ind_fama', "series": 'closes', "params": [0.5, 0.05], "lines": [None]},
    'IndFRAMA': {"func": 'ind_frama', "series": 'closes', "params": [16], "lines": [None]},
    'IndFibonacciPivotPoints': {"func": 'ind_fibonacci_pivot_points', "series": 'bars', "params": [1], "lines": [('field', 'pivot'), ('field', 'r1'), ('field', 's1')]},
    'IndFisherTransform': {"func": 'ind_fisher_transform', "series": 'closes', "params": [10], "lines": [None]},
    'IndFractalDimension': {"func": 'ind_fractal_dimension', "series": 'bars', "params": [50], "lines": [None]},
    'IndFractalDimensionIndex': {"func": 'ind_fractal_dimension_index', "series": 'closes', "params": [30], "lines": [None]},
    'IndFractalDown': {"func": 'ind_fractal_down', "series": 'bars', "params": [], "lines": [None]},
    'IndFractalUp': {"func": 'ind_fractal_up', "series": 'bars', "params": [], "lines": [None]},
    'IndGannHiLoActivator': {"func": 'ind_gann_hilo_activator', "series": 'bars', "params": [3], "lines": [None]},
    'IndGannSwingOscillator': {"func": 'ind_gann_swing_oscillator', "series": 'bars', "params": [], "lines": [None]},
    'IndGarmanKlassVolatility': {"func": 'ind_garman_klass_volatility', "series": 'bars', "params": [20], "lines": [None]},
    'IndGatorOscillator': {"func": 'ind_gator', "series": 'closes', "params": [], "lines": [('field', 'upper'), ('field', 'lower')]},
    'IndGaussianMA': {"func": 'ind_gaussian_ma', "series": 'closes', "params": [14], "lines": [None]},
    'IndGopalakrishnanRangeIndex': {"func": 'ind_gopalakrishnan_range_index', "series": 'bars', "params": [20], "lines": [None]},
    'IndGuppyMMA': {"func": 'ind_guppy_mma', "series": 'closes', "params": [], "lines": [('index', 0), ('index', 1), ('index', 2), ('index', 3), ('index', 4), ('index', 5), ('index', 6), ('index', 7), ('index', 8), ('index', 9), ('index', 10), ('index', 11)]},
    'IndHMA': {"func": 'ind_hma', "series": 'closes', "params": [16], "lines": [None]},
    'IndHalfTrend': {"func": 'ind_half_trend', "series": 'bars', "params": [2, 2.0], "lines": [None]},
    'IndHighLowRange': {"func": 'ind_high_low_range', "series": 'bars', "params": [20], "lines": [None]},
    'IndHistoricalVolatility': {"func": 'ind_historical_volatility', "series": 'bars', "params": [20], "lines": [None]},
    'IndHurstExponent': {"func": 'ind_hurst_exponent', "series": 'bars', "params": [50], "lines": [None]},
    'IndInertia': {"func": 'ind_inertia', "series": 'closes', "params": [20], "lines": [None]},
    'IndIntradayIntensityIndex': {"func": 'ind_intraday_intensity_index', "series": 'bars', "params": [21], "lines": [None]},
    'IndIntradayMomentumIndex': {"func": 'ind_intraday_momentum_index', "series": 'bars', "params": [14], "lines": [None]},
    'IndInverseFisherTransform': {"func": 'ind_inverse_fisher_transform', "series": 'closes', "params": [14], "lines": [None]},
    'IndJurikMovingAverage': {"func": 'ind_jurik_moving_average', "series": 'closes', "params": [20], "lines": [None]},
    'IndJurikVelocity': {"func": 'ind_jurik_velocity', "series": 'closes', "params": [14], "lines": [None]},
    'IndKAMA': {"func": 'ind_kama', "series": 'closes', "params": [10, 2, 30], "lines": [None]},
    'IndKDJ': {"func": 'ind_kdj', "series": 'bars', "params": [9, 3], "lines": [('field', 'k'), ('field', 'd'), ('field', 'j')]},
    'IndKST': {"func": 'ind_kst', "series": 'closes', "params": [], "lines": [None]},
    'IndKairi': {"func": 'ind_kairi', "series": 'closes', "params": [25], "lines": [None]},
    'IndKeltnerBandwidth': {"func": 'ind_keltner_bandwidth', "series": 'bars', "params": [20, 2.0], "lines": [None]},
    'IndKeltnerChannels': {"func": 'ind_keltner_channels', "series": 'bars', "params": [20, 2.0], "lines": [('field', 'upper'), ('field', 'middle'), ('field', 'lower')]},
    'IndKijunSen': {"func": 'ind_kijun_sen', "series": 'bars', "params": [26], "lines": [None]},
    'IndKlingerVolumeOscillator': {"func": 'ind_klinger_volume_oscillator', "series": 'bars', "params": [14], "lines": [('field', 'kvo'), ('field', 'signal')]},
    'IndKurtosis': {"func": 'ind_kurtosis', "series": 'bars', "params": [20], "lines": [None]},
    'IndLSMA': {"func": 'ind_lsma', "series": 'closes', "params": [14], "lines": [None]},
    'IndLaguerreFilter': {"func": 'ind_laguerre_filter', "series": 'closes', "params": [0.8], "lines": [None]},
    'IndLaguerreRSI': {"func": 'ind_laguerre_rsi', "series": 'closes', "params": [0.8], "lines": [None]},
    'IndLinReg': {"func": 'ind_linreg', "series": 'closes', "params": [14], "lines": [None]},
    'IndLinRegAngle': {"func": 'ind_linreg_angle', "series": 'closes', "params": [14], "lines": [None]},
    'IndLinRegIntercept': {"func": 'ind_linreg_intercept', "series": 'closes', "params": [14], "lines": [None]},
    'IndLinRegSlope': {"func": 'ind_linreg_slope', "series": 'closes', "params": [14], "lines": [None]},
    'IndLinearRegressionForecast': {"func": 'ind_linear_regression_forecast', "series": 'bars', "params": [14], "lines": [None]},
    'IndLinearRegressionIntercept': {"func": 'ind_linear_regression_intercept', "series": 'bars', "params": [14], "lines": [None]},
    'IndLinearRegressionOscillator': {"func": 'ind_linear_regression_oscillator', "series": 'closes', "params": [14], "lines": [None]},
    'IndLinearRegressionSlope': {"func": 'ind_linear_regression_slope', "series": 'bars', "params": [14], "lines": [None]},
    'IndMACD': {"func": 'ind_macd', "series": 'closes', "params": [12, 26, 9], "lines": [('field', 'macd'), ('field', 'signal'), ('field', 'histogram')]},
    'IndMACDHistogram': {"func": 'ind_macd_histogram', "series": 'closes', "params": [12, 26, 9], "lines": [None]},
    'IndMACDofRSI': {"func": 'ind_macd_of_rsi', "series": 'closes', "params": [14, 12, 26], "lines": [None]},
    'IndMAEnvelopeLower': {"func": 'ind_ma_envelope_lower', "series": 'closes', "params": [20, 2.5], "lines": [None]},
    'IndMAEnvelopeUpper': {"func": 'ind_ma_envelope_upper', "series": 'closes', "params": [20, 2.5], "lines": [None]},
    'IndMAMA': {"func": 'ind_mama', "series": 'closes', "params": [0.5, 0.05], "lines": [None]},
    'IndMassIndex': {"func": 'ind_mass_index', "series": 'bars', "params": [25], "lines": [None]},
    'IndMcGinley': {"func": 'ind_mcginley', "series": 'closes', "params": [14], "lines": [None]},
    'IndMedianMA': {"func": 'ind_median_ma', "series": 'closes', "params": [14], "lines": [None]},
    'IndMedianPrice': {"func": 'ind_median_price', "series": 'bars', "params": [20], "lines": [None]},
    'IndMinusDI': {"func": 'ind_minus_di', "series": 'bars', "params": [14], "lines": [None]},
    'IndMomentum': {"func": 'ind_momentum', "series": 'closes', "params": [10], "lines": [None]},
    'IndMoneyFlowIndex': {"func": 'ind_money_flow_index', "series": 'bars', "params": [14], "lines": [None]},
    'IndMoneyFlowVolume': {"func": 'ind_money_flow_volume', "series": 'bars', "params": [1], "lines": [None]},
    'IndMovingAverageRibbon': {"func": 'ind_ma_ribbon', "series": 'closes', "params": [], "lines": [('index', 0), ('index', 1), ('index', 2), ('index', 3), ('index', 4), ('index', 5)]},
    'IndNATR': {"func": 'ind_natr', "series": 'bars', "params": [14], "lines": [None]},
    'IndNegativeVolumeIndex': {"func": 'ind_negative_volume_index', "series": 'bars', "params": [1], "lines": [None]},
    'IndNormalizedROC': {"func": 'ind_normalized_roc', "series": 'closes', "params": [12, 20], "lines": [None]},
    'IndOBV': {"func": 'ind_obv', "series": 'bars', "params": [1], "lines": [None]},
    'IndPPO': {"func": 'ind_ppo', "series": 'closes', "params": [12, 26], "lines": [None]},
    'IndPSAR': {"func": 'ind_psar', "series": 'bars', "params": [0.02, 0.2], "lines": [None]},
    'IndParkinsonVolatility': {"func": 'ind_parkinson_volatility', "series": 'bars', "params": [20], "lines": [None]},
    'IndPercentRank': {"func": 'ind_percent_rank', "series": 'closes', "params": [14], "lines": [None]},
    'IndPercentageVolumeOscillator': {"func": 'ind_percentage_volume_oscillator', "series": 'bars', "params": [14], "lines": [None]},
    'IndPercentileRank': {"func": 'ind_percentile_rank', "series": 'bars', "params": [20], "lines": [None]},
    'IndPivotPoint': {"func": 'ind_pivot_point', "series": 'bars', "params": [], "lines": [None]},
    'IndPlusDI': {"func": 'ind_plus_di', "series": 'bars', "params": [14], "lines": [None]},
    'IndPositiveVolumeIndex': {"func": 'ind_positive_volume_index', "series": 'bars', "params": [1], "lines": [None]},
    'IndPrettyGoodOscillator': {"func": 'ind_pretty_good_oscillator', "series": 'bars', "params": [14], "lines": [None]},
    'IndPriceMomentumOscillator': {"func": 'ind_price_momentum_oscillator', "series": 'closes', "params": [35, 20], "lines": [None]},
    'IndQStick': {"func": 'ind_qstick', "series": 'bars', "params": [14], "lines": [None]},
    'IndRMA': {"func": 'ind_rma', "series": 'closes', "params": [14], "lines": [None]},
    'IndROC': {"func": 'ind_roc', "series": 'closes', "params": [12], "lines": [None]},
    'IndROCR': {"func": 'ind_rocr', "series": 'closes', "params": [12], "lines": [None]},
    'IndRSI': {"func": 'ind_rsi', "series": 'closes', "params": [14], "lines": [None]},
    'IndRSX': {"func": 'ind_rsx', "series": 'closes', "params": [14], "lines": [None]},
    'IndRSquared': {"func": 'ind_r_squared', "series": 'bars', "params": [14], "lines": [None]},
    'IndRWIHigh': {"func": 'ind_rwi_high', "series": 'bars', "params": [14], "lines": [None]},
    'IndRWILow': {"func": 'ind_rwi_low', "series": 'bars', "params": [14], "lines": [None]},
    'IndRainbowOscillator': {"func": 'ind_rainbow_oscillator', "series": 'closes', "params": [10], "lines": [None]},
    'IndRangeExpansionIndex': {"func": 'ind_range_expansion_index', "series": 'bars', "params": [8], "lines": [None]},
    'IndReflex': {"func": 'ind_reflex', "series": 'bars', "params": [10], "lines": [None]},
    'IndRegressionChannel': {"func": 'ind_regression_channel', "series": 'closes', "params": [20, 2.0], "lines": [('field', 'upper'), ('field', 'mid'), ('field', 'lower')]},
    'IndRelativeMomentumIndex': {"func": 'ind_relative_momentum_index', "series": 'closes', "params": [20, 5], "lines": [None]},
    'IndRelativeVigorIndex': {"func": 'ind_relative_vigor_index', "series": 'bars', "params": [10], "lines": [None]},
    'IndRelativeVolatilityIndex': {"func": 'ind_relative_volatility_index', "series": 'bars', "params": [10], "lines": [None]},
    'IndRelativeVolume': {"func": 'ind_relative_volume', "series": 'bars', "params": [20], "lines": [None]},
    'IndRogersSatchellVolatility': {"func": 'ind_rogers_satchell_volatility', "series": 'bars', "params": [20], "lines": [None]},
    'IndRoofingFilter': {"func": 'ind_roofing_filter', "series": 'closes', "params": [10, 48], "lines": [None]},
    'IndSMA': {"func": 'ind_sma', "series": 'closes', "params": [14], "lines": [None]},
    'IndSMI': {"func": 'ind_smi', "series": 'bars', "params": [13], "lines": [None]},
    'IndSMMA': {"func": 'ind_smma', "series": 'closes', "params": [14], "lines": [None]},
    'IndSSLChannel': {"func": 'ind_ssl_channel', "series": 'bars', "params": [10], "lines": [None]},
    'IndSchaffTrendCycle': {"func": 'ind_schaff_trend_cycle', "series": 'closes', "params": [23, 50, 10], "lines": [None]},
    'IndSenkouSpanA': {"func": 'ind_senkou_span_a', "series": 'bars', "params": [9, 26], "lines": [None]},
    'IndSenkouSpanB': {"func": 'ind_senkou_span_b', "series": 'bars', "params": [52], "lines": [None]},
    'IndShannonEntropy': {"func": 'ind_shannon_entropy', "series": 'bars', "params": [20], "lines": [None]},
    'IndSineWMA': {"func": 'ind_sine_wma', "series": 'closes', "params": [14], "lines": [None]},
    'IndSineWave': {"func": 'ind_sine_wave', "series": 'closes', "params": [], "lines": [('field', 'sine'), ('field', 'lead_sine')]},
    'IndSkewness': {"func": 'ind_skewness', "series": 'bars', "params": [20], "lines": [None]},
    'IndSmoothedROC': {"func": 'ind_smoothed_roc', "series": 'closes', "params": [12, 25], "lines": [None]},
    'IndSpearmanRank': {"func": 'ind_spearman_rank', "series": 'closes', "params": [14], "lines": [None]},
    'IndSpecialK': {"func": 'ind_special_k', "series": 'closes', "params": [], "lines": [None]},
    'IndStandardError': {"func": 'ind_standard_error', "series": 'bars', "params": [14], "lines": [None]},
    'IndStandardPivotPoints': {"func": 'ind_standard_pivot_points', "series": 'bars', "params": [1], "lines": [('field', 'pivot'), ('field', 'r1'), ('field', 's1')]},
    'IndStdDev': {"func": 'ind_stddev', "series": 'bars', "params": [20], "lines": [None]},
    'IndStochRSI': {"func": 'ind_stoch_rsi', "series": 'closes', "params": [14], "lines": [None]},
    'IndStochasticFast': {"func": 'ind_stochastic_fast', "series": 'bars', "params": [14, 3], "lines": [('field', 'k'), ('field', 'd')]},
    'IndStochasticFull': {"func": 'ind_stochastic_full', "series": 'bars', "params": [14, 3, 3], "lines": [('field', 'k'), ('field', 'd')]},
    'IndStochasticPop': {"func": 'ind_stochastic_pop', "series": 'bars', "params": [14], "lines": [None]},
    'IndStochasticSlow': {"func": 'ind_stochastic_slow', "series": 'bars', "params": [14, 3], "lines": [('field', 'k'), ('field', 'd')]},
    'IndSuperSmoother': {"func": 'ind_super_smoother', "series": 'closes', "params": [10], "lines": [None]},
    'IndSupertrend': {"func": 'ind_supertrend', "series": 'bars', "params": [10, 3.0], "lines": [None]},
    'IndSwenlinTradingOscillator': {"func": 'ind_swenlin_trading_oscillator', "series": 'closes', "params": [35, 20, 10], "lines": [None]},
    'IndSwingIndex': {"func": 'ind_swing_index', "series": 'bars', "params": [1.0], "lines": [None]},
    'IndT3': {"func": 'ind_t3', "series": 'closes', "params": [5, 0.7], "lines": [None]},
    'IndTDSequential': {"func": 'ind_td_sequential', "series": 'closes', "params": [], "lines": [None]},
    'IndTEMA': {"func": 'ind_tema', "series": 'closes', "params": [14], "lines": [None]},
    'IndTRIMA': {"func": 'ind_trima', "series": 'closes', "params": [14], "lines": [None]},
    'IndTRIX': {"func": 'ind_trix', "series": 'closes', "params": [14], "lines": [None]},
    'IndTSF': {"func": 'ind_tsf', "series": 'closes', "params": [14], "lines": [None]},
    'IndTSI': {"func": 'ind_tsi', "series": 'closes', "params": [25, 13], "lines": [None]},
    'IndTSMA': {"func": 'ind_tsma', "series": 'closes', "params": [14], "lines": [None]},
    'IndTTMSqueeze': {"func": 'ind_ttm_squeeze', "series": 'bars', "params": [20, 2.0], "lines": [('field', 'squeeze'), ('field', 'ratio')]},
    'IndTenkanSen': {"func": 'ind_tenkan_sen', "series": 'bars', "params": [9], "lines": [None]},
    'IndTrendFlex': {"func": 'ind_trend_flex', "series": 'closes', "params": [10], "lines": [None]},
    'IndTrendIntensityIndex': {"func": 'ind_trend_intensity', "series": 'closes', "params": [30], "lines": [None]},
    'IndTrueRange': {"func": 'ind_true_range', "series": 'bars', "params": [1], "lines": [None]},
    'IndTwiggsMoneyFlow': {"func": 'ind_twiggs_money_flow', "series": 'bars', "params": [21], "lines": [None]},
    'IndTypicalPrice': {"func": 'ind_typical_price', "series": 'bars', "params": [1], "lines": [None]},
    'IndUTBot': {"func": 'ind_ut_bot', "series": 'bars', "params": [10, 1.0], "lines": [None]},
    'IndUlcerIndex': {"func": 'ind_ulcer_index', "series": 'bars', "params": [14], "lines": [None]},
    'IndUltimateOscillator': {"func": 'ind_ultimate_oscillator', "series": 'bars', "params": [7, 14, 28], "lines": [None]},
    'IndUpDownRatio': {"func": 'ind_up_down_ratio', "series": 'bars', "params": [14], "lines": [None]},
    'IndUpDownVolumeRatio': {"func": 'ind_up_down_volume_ratio', "series": 'bars', "params": [14], "lines": [None]},
    'IndVHF': {"func": 'ind_vhf', "series": 'bars', "params": [28], "lines": [None]},
    'IndVIDYA': {"func": 'ind_vidya', "series": 'closes', "params": [14], "lines": [None]},
    'IndVWAP': {"func": 'ind_vwap', "series": 'bars', "params": [1], "lines": [None]},
    'IndVWAPBands': {"func": 'ind_vwap_bands', "series": 'bars', "params": [1, 1.0], "lines": [('field', 'upper'), ('field', 'vwap'), ('field', 'lower')]},
    'IndVWEMA': {"func": 'ind_vwema', "series": 'bars', "params": [14], "lines": [None]},
    'IndVWMA': {"func": 'ind_vwma', "series": 'bars', "params": [20], "lines": [None]},
    'IndVariance': {"func": 'ind_variance', "series": 'bars', "params": [20], "lines": [None]},
    'IndVolatilityRatio': {"func": 'ind_volatility_ratio', "series": 'bars', "params": [14], "lines": [None]},
    'IndVolatilityStop': {"func": 'ind_volatility_stop', "series": 'bars', "params": [14, 3.0], "lines": [None]},
    'IndVolumeAverage': {"func": 'ind_volume_average', "series": 'bars', "params": [20], "lines": [None]},
    'IndVolumeDelta': {"func": 'ind_volume_delta', "series": 'bars', "params": [1], "lines": [None]},
    'IndVolumeOscillator': {"func": 'ind_volume_oscillator', "series": 'bars', "params": [14], "lines": [None]},
    'IndVolumePriceTrend': {"func": 'ind_volume_price_trend', "series": 'bars', "params": [1], "lines": [None]},
    'IndVolumeRateOfChange': {"func": 'ind_volume_rate_of_change', "series": 'bars', "params": [14], "lines": [None]},
    'IndVolumeWeightedMovingAverage': {"func": 'ind_volume_weighted_moving_average', "series": 'bars', "params": [20], "lines": [None]},
    'IndVolumeZoneOscillator': {"func": 'ind_volume_zone_oscillator', "series": 'bars', "params": [14], "lines": [None]},
    'IndVortex': {"func": 'ind_vortex', "series": 'bars', "params": [14], "lines": [('field', 'plus'), ('field', 'minus')]},
    'IndWMA': {"func": 'ind_wma', "series": 'closes', "params": [14], "lines": [None]},
    'IndWaveTrend': {"func": 'ind_wave_trend', "series": 'bars', "params": [10, 21], "lines": [None]},
    'IndWeightedClose': {"func": 'ind_weighted_close', "series": 'bars', "params": [1], "lines": [None]},
    'IndWilderVolatilitySystem': {"func": 'ind_wilder_volatility_system', "series": 'bars', "params": [14, 3.0], "lines": [None]},
    'IndWildersMA': {"func": 'ind_wilders_ma', "series": 'closes', "params": [14], "lines": [None]},
    'IndWilliamsAccumulationDistribution': {"func": 'ind_williams_ad', "series": 'bars', "params": [], "lines": [None]},
    'IndWilliamsR': {"func": 'ind_williams_r', "series": 'bars', "params": [14], "lines": [None]},
    'IndWoodiePivotPoints': {"func": 'ind_woodie_pivot_points', "series": 'bars', "params": [1], "lines": [('field', 'pivot'), ('field', 'r1'), ('field', 's1')]},
    'IndYangZhangVolatility': {"func": 'ind_yang_zhang_volatility', "series": 'bars', "params": [20], "lines": [None]},
    'IndZLEMA': {"func": 'ind_zlema', "series": 'closes', "params": [14], "lines": [None]},
    'IndZScore': {"func": 'ind_z_score', "series": 'bars', "params": [20], "lines": [None]},
    'IndZeroLagMACD': {"func": 'ind_zero_lag_macd', "series": 'closes', "params": [12, 26, 9], "lines": [None]},
    'IndZigZag': {"func": 'ind_zigzag', "series": 'bars', "params": [5.0], "lines": [None]},
}


def compute_lines(kind, bars, params=None):
    """Plotted lines for *kind* from OHLCV *bars*.

    *bars* is a list of (open, high, low, close, volume)
    tuples. Returns a list of series (one float per bar,
    NaN where the indicator has no value yet), in the
    order the widget plots them. *params* overrides the
    kind's default parameters positionally.
    """
    entry = INDICATOR_INFO[kind]
    func = globals()[entry["func"]]
    use = list(entry["params"] if params is None else params)
    if entry["series"] == "bars":
        result = func(bars, *use)
    else:
        result = func(_closes(bars), *use)
    lines = []
    for sel in entry["lines"]:
        if sel is None:
            lines.append(result)
        elif sel[0] == "field":
            lines.append(getattr(result, sel[1]))
        else:
            lines.append(result.lines[sel[1]])
    return lines


def _bars(widget):
    """Bars a widget plots: its own series when set, else
    the built-in demo series (same fallback as StockWidget).
    A cleared widget (own series == []) plots nothing.
    """
    own = widget._series
    if own is not None:
        return own
    return demo_series()


def indicator_names():
    """All 250 indicator palette kinds, in palette order."""
    return list(INDICATOR_INFO)