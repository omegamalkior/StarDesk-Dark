# StarDesk 2.0.0.268 additions: colours that 2.0 introduced and the 1.6 patch data never saw.
#  * SVG icons: 2.0 draws its spinners, close / help / chevron glyphs and port-mapping icons in #606266 (and a
#    few nearby greys). On the dark theme those vanish, so they get the same light-grey treatment as the 1.6 icons.
#  * UTF-16 stylesheets of the new membership / subscription screens (MemberStateCard, MemberBenefitCard,
#    CancelGuidePanel and their buttons). Each whole string is replaced (same length, padded with spaces).
# Writes patch20.json ([old, dark, amoled] hex), which gen_headers.py appends to the pattern list.
import json, struct, sys
sys.path.insert(0, '.')
from pe import PE
p = PE('stardesk/bin/StarDesk.exe'); d = p.d
M = {n: c for n, o, c in json.load(open('mumu.json'))}
A = {n: c for n, o, c in json.load(open('amoled.json'))}
out = []
def add(old, dark, amo):
    assert len(dark) <= len(old) and len(amo) <= len(old), (old, dark, amo)
    if isinstance(old, str):
        o = old.encode('utf-16-le'); dn = dark.ljust(len(old)).encode('utf-16-le'); an = amo.ljust(len(old)).encode('utf-16-le')
    else:
        o, dn, an = old, dark.ljust(len(old), b' '), amo.ljust(len(old), b' ')
    n = d.count(o)
    assert n >= 1, old
    out.append([o.hex(), dn.hex(), an.hex()])
def hx(c, a=255): return ('#%02X%02X%02X' % tuple(c[:3])) if a == 255 else '#%02X%02X%02X%02X' % (a, c[0], c[1], c[2])
def short(c): return '#' + ''.join('%x' % round(v / 17) for v in c[:3])   # 3-digit form where space is tight
def tok(name, theme): return (M if theme == 0 else A)[name]
def white(a): return hx((255, 255, 255), round(a * 255))

# ---- SVG greys (attribute values keep their length) ----
GLYPH = {   # light-theme grey -> (Dark, AMOLED)
    '#606266': ('#C8C9CC', '#C8C9CC'),   # regular glyphs: spinners, close, help, chevrons, menu triangle
    '#646464': ('#C6C6C6', '#C6C6C6'),
    '#626263': ('#C7C7C7', '#C7C7C7'),
    '#8A8D91': ('#75787C', '#6A6D71'),   # disabled glyphs: dimmer than normal ones on dark
    '#A7A7A7': ('#5E5E5E', '#4A4A4A'),
}
for light, (dk, am) in GLYPH.items():
    for attr in (b'fill', b'stroke'):
        o = attr + b'="' + light.encode() + b'"'
        if d.count(o):
            add(o, attr + b'="' + dk.encode() + b'"', attr + b'="' + am.encode() + b'"')

# ---- UTF-16 stylesheets of the 2.0 membership screens ----
def themed(fn):
    return fn(0), fn(1)
CARD = lambda t: hx(tok('kFillGray240', t))          # tinted cards on a white panel (#f0f5f8 / #f7fafc / #f8fbfd)
SURF = lambda t: hx(tok('kFillSolidWhite', t))       # white panels
def S(old, fn):
    dk, am = fn(0), fn(1); add(old, dk, am)
S('background-color: rgba(0,0,0,0.1);', lambda t: 'background-color: %s;' % white(0.1))
S('background-color: rgba(0,0,0,0.06);', lambda t: 'background-color: %s;' % white(0.06))
S('background-color:rgba(0,0,0,0.08);', lambda t: 'background-color:%s;' % white(0.08))
S('QWidget#MemberStateCard{background-color:#f0f5f8;border:1px solid rgba(0,0,0,0.1);border-radius:8px;}',
  lambda t: 'QWidget#MemberStateCard{background-color:%s;border:1px solid %s;border-radius:8px;}' % (CARD(t), white(0.1)))
S('QWidget#MemberBenefitCard{background-color:#f7fafc;border:1px solid rgba(0,0,0,0.06);border-radius:8px;}',
  lambda t: 'QWidget#MemberBenefitCard{background-color:%s;border:1px solid %s;border-radius:8px;}' % (CARD(t), white(0.08)))
# black call-to-action button with white text -> light button with dark text (Windows dark-theme style)
S('QPushButton{background-color:rgba(0,0,0,0.9);color:white;border:none;border-radius:4px;font-size:16px;font-weight:700;padding:0 20px;}'
  'QPushButton:hover{background-color:rgba(0,0,0,0.8);}QPushButton:pressed{background-color:rgba(0,0,0,0.7);}',
  lambda t: 'QPushButton{background-color:%s;color:#141414;border:none;border-radius:4px;font-size:16px;font-weight:700;padding:0 20px;}'
            'QPushButton:hover{background-color:%s;}QPushButton:pressed{background-color:%s;}' % (white(0.9), white(0.8), white(0.7)))
S('QWidget#CancelGuidePanel{background:white;border:1px solid rgba(117,117,117,0.45);border-radius:7px;}',
  lambda t: 'QWidget#CancelGuidePanel{background:%s;border:1px solid %s;border-radius:7px;}' % (SURF(t), white(0.16)))
S('background-color:white;border-top-left-radius:7px;border-top-right-radius:7px;',
  lambda t: 'background-color:%s;border-top-left-radius:7px;border-top-right-radius:7px;' % short(tok('kFillSolidWhite', t)))
S('background-color:#f8fbfd;border-bottom-left-radius:7px;border-bottom-right-radius:7px;',
  lambda t: 'background-color:%s;border-bottom-left-radius:7px;border-bottom-right-radius:7px;' % CARD(t))
S(" <a href='account_center' style='color:#3a7bfc;text-decoration:none;'>",
  lambda t: " <a href='account_center' style='color:%s;text-decoration:none;'>" % hx(tok('kTextBrand', t)))
# My Account window: the benefits panel and the info card are tinted panels like MemberStateCard; benefit cards of
# an active plan are white in the light theme, so on dark they are the window surface (one step lighter than the panel)
S('QWidget#MemberBenefitsGrid{background-color:#f8fbfd;border:1px solid rgba(0,0,0,0.1);border-radius:8px;}',
  lambda t: 'QWidget#MemberBenefitsGrid{background-color:%s;border:1px solid %s;border-radius:8px;}' % (CARD(t), white(0.1)))
S('QWidget#MemberInfoCard{background-color:#f8fbfd;border:1px solid rgba(0,0,0,0.1);border-radius:8px;}',
  lambda t: 'QWidget#MemberInfoCard{background-color:%s;border:1px solid %s;border-radius:8px;}' % (CARD(t), white(0.1)))
S('QWidget#MemberBenefitCard{background-color:white;border:1px solid rgba(0,0,0,0.1);border-radius:8px;}',
  lambda t: 'QWidget#MemberBenefitCard{background-color:%s;border:1px solid %s;border-radius:8px;}' % (short(tok('kFillSolidWhite', t)), white(0.1)))
# remote terminal password dialog: TerminalPasswordDialog::paintEvent fills its footer with QColor("#F8FBFD"),
# a bare UTF-16 literal (the trailing NUL keeps the pattern on the standalone string)
o16 = '#F8FBFD'.encode('utf-16-le')
add(o16 + b'\x00\x00', CARD(0).encode('utf-16-le') + b'\x00\x00', CARD(1).encode('utf-16-le') + b'\x00\x00')
# link-style buttons and links in the membership / cancel-guide text: theme link colour
S('QPushButton{background:transparent;border:none;color:#3a7bfc;font-size:14px;text-align:left;padding:0;}',
  lambda t: 'QPushButton{background:transparent;border:none;color:%s;font-size:14px;text-align:left;padding:0;}' % hx(tok('kTextBrand', t)))
S("' style='color:#3a7bfc;text-decoration:none;'>",
  lambda t: "' style='color:%s;text-decoration:none;'>" % hx(tok('kTextBrand', t)))
# blue button: theme accent; dark text on the bright Dark-theme cyan, white text on AMOLED's deeper blue
def lumi(c): return (0.299 * c[0] + 0.587 * c[1] + 0.114 * c[2]) / 255
S('QPushButton{background-color:#3a7bfc;color:white;border:1px solid rgba(255,255,255,0.08);border-radius:4px;font-size:14px;}'
  'QPushButton:hover{background-color:#2f6df0;}QPushButton:pressed{background-color:#255fda;}',
  lambda t: 'QPushButton{background-color:%s;color:%s;border:1px solid rgba(255,255,255,0.08);border-radius:4px;font-size:14px;}'
            'QPushButton:hover{background-color:%s;}QPushButton:pressed{background-color:%s;}' % (
                hx(tok('kFillLoginBrand', t)), '#123' if lumi(tok('kFillLoginBrand', t)) > 0.55 else 'white',
                hx(tok('kFillLoginBrandHover', t)), hx(tok('kFillLoginBrandPressed', t))))
json.dump(out, open('patch20.json', 'w'))
for o, n, a in out:
    ob = bytes.fromhex(o)
    t = ob.decode('utf-16-le') if b'\x00' in ob[1:8:2] else ob.decode()
    print(d.count(ob), t[:70])
print(len(out), 'patterns')
