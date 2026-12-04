"""Tiny SVG chart writer (standard library only) for the report figures.

    line_chart(path, title, xlabel, ylabel, series, marks=...)
    bar_chart(path, title, xlabel, ylabel, labels, values, highlight=...)
"""

from xml.sax.saxutils import escape

W, H = 760, 440
L, R, T, B = 70, 30, 60, 60          # margins: left, right, top, bottom
COLORS = ["#534AB7", "#0F6E56", "#D85A30", "#185FA5", "#993556"]


def _nice_max(v):
    """Round v up to a tidy axis maximum (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6 or 8 times a power of ten)."""
    if v <= 0:
        return 1
    p = 1
    while p * 10 <= v:
        p *= 10
    for m in (1, 1.2, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10):
        if m * p >= v:
            return m * p
    return 10 * p


def _frame(title, xlabel, ylabel, ymax, yticks=5):
    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" font-family="sans-serif">',
        f"<title>{escape(title)}</title>",
        f'<rect width="{W}" height="{H}" fill="white"/>',
        f'<text x="{L}" y="32" font-size="18" font-weight="bold">{escape(title)}</text>',
        f'<line x1="{L}" y1="{H - B}" x2="{W - R}" y2="{H - B}" stroke="#444"/>',
        f'<line x1="{L}" y1="{T}" x2="{L}" y2="{H - B}" stroke="#444"/>',
        f'<text x="{(L + W - R) / 2}" y="{H - 15}" font-size="13" text-anchor="middle">{escape(xlabel)}</text>',
        f'<text x="18" y="{(T + H - B) / 2}" font-size="13" text-anchor="middle" '
        f'transform="rotate(-90 18 {(T + H - B) / 2})">{escape(ylabel)}</text>',
    ]
    for k in range(yticks + 1):
        v = ymax * k / yticks
        y = _y(v, ymax)
        out.append(f'<line x1="{L}" y1="{y:.1f}" x2="{W - R}" y2="{y:.1f}" stroke="#ddd"/>')
        label = f"{v:g}" if v < 1000 else f"{v:,.0f}"
        out.append(f'<text x="{L - 8}" y="{y + 4:.1f}" font-size="12" text-anchor="end">{label}</text>')
    return out


def _y(v, ymax):
    return H - B - (H - B - T) * v / ymax


def line_chart(path, title, xlabel, ylabel, series, xs=None, marks=(), notes=(), ymax=None):
    """series: list of (name, [y values]). xs: shared x values (default 0..n-1).
    marks: list of (x, label) vertical markers. notes: extra lines of text under the title."""
    n = max(len(ys) for _, ys in series)
    xs = list(xs) if xs is not None else list(range(n))
    ymax = ymax or _nice_max(max(max(ys) for _, ys in series))
    xmin, xmax = min(xs), max(xs)
    span = (xmax - xmin) or 1
    X = lambda x: L + (W - L - R) * (x - xmin) / span

    out = _frame(title, xlabel, ylabel, ymax)
    for k, text in enumerate(notes):
        out.append(f'<text x="{W - R}" y="{T - 8 - 16 * (len(notes) - 1 - k)}" font-size="12" '
                   f'text-anchor="end" fill="#555">{escape(text)}</text>')
    step = max(1, len(xs) // 10)
    for k, x in enumerate(xs):
        if k % step == 0 or k == len(xs) - 1:
            out.append(f'<text x="{X(x):.1f}" y="{H - B + 18}" font-size="12" text-anchor="middle">{x:g}</text>')
    for x, label in marks:
        out.append(f'<line x1="{X(x):.1f}" y1="{T}" x2="{X(x):.1f}" y2="{H - B}" stroke="#E24B4A" '
                   f'stroke-width="2" stroke-dasharray="6 4"/>')
        out.append(f'<text x="{X(x) + 6:.1f}" y="{T + 14}" font-size="12" fill="#E24B4A">{escape(label)}</text>')
    for i, (name, ys) in enumerate(series):
        c = COLORS[i % len(COLORS)]
        pts = " ".join(f"{X(xs[k]):.1f},{_y(v, ymax):.1f}" for k, v in enumerate(ys))
        out.append(f'<polyline points="{pts}" fill="none" stroke="{c}" stroke-width="2.5"/>')
        if len(ys) <= 60:
            for k, v in enumerate(ys):
                out.append(f'<circle cx="{X(xs[k]):.1f}" cy="{_y(v, ymax):.1f}" r="3.5" fill="{c}"/>')
        if len(series) > 1:
            ly = T + 18 + 18 * i
            out.append(f'<line x1="{W - R - 170}" y1="{ly}" x2="{W - R - 145}" y2="{ly}" stroke="{c}" stroke-width="3"/>')
            out.append(f'<text x="{W - R - 138}" y="{ly + 4}" font-size="12">{escape(name)}</text>')
    out.append("</svg>")
    with open(path, "w") as f:
        f.write("\n".join(out))


def bar_chart(path, title, xlabel, ylabel, labels, values, highlight=(), notes=()):
    """One bar per label. Bars whose index is in highlight are drawn in teal."""
    ymax = _nice_max(max(values))
    out = _frame(title, xlabel, ylabel, ymax)
    for k, text in enumerate(notes):
        out.append(f'<text x="{W - R}" y="{T - 8 - 16 * (len(notes) - 1 - k)}" font-size="12" '
                   f'text-anchor="end" fill="#555">{escape(text)}</text>')
    n = len(values)
    slot = (W - L - R) / n
    bw = slot * 0.7
    for k, (lab, v) in enumerate(zip(labels, values)):
        x = L + slot * k + (slot - bw) / 2
        y = _y(v, ymax)
        c = COLORS[1] if k in highlight else "#B4B2A9"
        out.append(f'<rect x="{x:.1f}" y="{y:.1f}" width="{bw:.1f}" height="{H - B - y:.1f}" fill="{c}"/>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{y - 5:.1f}" font-size="12" text-anchor="middle">{v:g}</text>')
        out.append(f'<text x="{x + bw / 2:.1f}" y="{H - B + 18}" font-size="12" text-anchor="middle">{escape(str(lab))}</text>')
    out.append("</svg>")
    with open(path, "w") as f:
        f.write("\n".join(out))
