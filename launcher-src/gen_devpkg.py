# Refresh the developer-integration sources from the current palettes and patterns.
import json,re,csv,io
import os
DEV = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'developer-patch')
TH = DEV + '/src/client_ui/uikit/theme'
D=json.load(open('mumu.json')); A=json.load(open('amoled.json'))
# Tokens where the launcher uses a binary-only workaround that the source doesn't need: kFillBlackAlpha64 is
# see-through in the launcher because it can't give the remote-session title bar its own token; the source
# does (kFillRemoteTitleBar), so scrollbar handles and icon-button hovers keep their white 25% here.
SOURCE_ONLY = {'kFillBlackAlpha64': [255, 255, 255, 64]}
D = [[n, o, SOURCE_ONLY.get(n, c)] for n, o, c in D]; A = [[n, o, SOURCE_ONLY.get(n, c)] for n, o, c in A]
argb=lambda c:(c[3]<<24)|(c[0]<<16)|(c[1]<<8)|c[2]
lightv=lambda o:(o[0]<<24)|(o[1]<<16)|(o[2]<<8)|o[3]
acc=open('accent.h').read()
roles=lambda n:[int(x) for x in re.search(n+r'\[TOKEN_COUNT\]=\{([^}]*)\}',acc).group(1).split(',')]
RD,RA=roles('kAccentShadeDark'),roles('kAccentShadeAmoled')
h=open(TH+'/theme_palettes.h').read()
head=h.split('inline constexpr QRgb kLight')[0]
# token count and names follow the palette (StarDesk 2.0 appended kFillGray250 as token 255)
head = re.sub(r'kTokenCount = \d+;', 'kTokenCount = %d;' % len(D), head)
head = re.sub(r'(kTokenNames\[kTokenCount\] = \{\n)(.*?)(\};)',
              lambda m: m.group(1) + ''.join('    "%s",\n' % n for n, o, c in D) + m.group(3), head, flags=re.S)
def arr(name,vals): return 'inline constexpr QRgb %s[kTokenCount] = {\n'%name+''.join('    0x%08Xu,  // %s\n'%(v,n) for v,(n,o,c) in zip(vals,D))+'};\n\n'
out=head+arr('kLight',[lightv(o) for n,o,c in D])+arr('kDark',[argb(c) for n,o,c in D])+arr('kAmoled',[argb(c) for n,o,c in A])
out+='''// Accent roles, for following the Windows accent colour (ThemeManager::setUseSystemAccent).
// -1 = not an accent colour. 0..6 = Windows AccentPalette shade (0 Light3, 1 Light2, 2 Light1,
// 3 Base, 4 Dark1, 5 Dark2, 6 Dark3); 7 = deep tint for backgrounds (uses Dark3).
// Accent buttons follow the Windows dark theme: rest = Light2, hover = Light1, pressed = Base
// (AccentFillColorDefault / Secondary / Tertiary), with dark text on them (TextOnAccentFillColorPrimary).
inline constexpr signed char kAccentRoleDark[kTokenCount] = {%s};
inline constexpr signed char kAccentRoleAmoled[kTokenCount] = {%s};

}}} // namespace client::theme::palette
'''%(','.join(map(str,RD)),','.join(map(str,RA)))
open(TH+'/theme_palettes.h','w',newline='\n').write(out)
with open(DEV+'/docs/theme/token_colors.csv','w',newline='') as f:
    w=csv.writer(f); w.writerow(['token','light_argb','dark_argb','amoled_argb','accent_role_dark','accent_role_amoled'])
    for (n,o,c),(n2,o2,c2),rd,ra in zip(D,A,RD,RA): w.writerow([n,'#%08X'%lightv(o),'#%08X'%argb(c),'#%08X'%argb(c2),rd,ra])
P={bytes.fromhex(o).decode('latin1'):(bytes.fromhex(n).decode('latin1').rstrip(),bytes.fromhex(a).decode('latin1').rstrip()) for o,n,a in json.load(open('allpatch.json')) if all(32<=b<127 for b in bytes.fromhex(o))}
m=open(TH+'/dark_color_maps.h').read(); cnt=0
def fixline(mm):
    global cnt
    fr=mm.group(1).encode().decode('unicode_escape')
    if fr in P and mm.group(0).count('","')==2:
        nd,na=P[fr]; esc=lambda s:s.replace('\\','\\\\').replace('"','\\"')
        new='{"%s","%s","%s"}'%(mm.group(1),esc(nd),esc(na))
        if new!=mm.group(0): cnt+=1
        return new
    return mm.group(0)
m=re.sub(r'\{"((?:[^"\\]|\\.)*)","(?:[^"\\]|\\.)*","(?:[^"\\]|\\.)*"\}',fixline,m)

# Colours that are new in StarDesk 2.0 (patch20.json, plus brand blues found by mumu_str.py):
# add the ones the maps don't list yet, keeping each list sorted.
def cesc(s): return s.replace('\\', '\\\\').replace('"', '\\"').replace('\n', '\\n')
def text(b): return b.decode('utf-16-le') if b'\x00' in b[1:8:2] else b.decode('latin1')
have = set(re.findall(r'\{"((?:[^"\\]|\\.)*)"', m))
def add_to(m, name, items):
    body = re.search(r'(inline constexpr ColorSwap %s\[\] = \{\n)(.*?)(\};)' % name, m, re.S)
    lines = body.group(2).splitlines(True); added = 0
    for fr, nd, na in items:
        if cesc(fr) in have: continue
        lines.append('    {"%s","%s","%s"},\n' % (cesc(fr), cesc(nd), cesc(na))); have.add(cesc(fr)); added += 1
    lines.sort(key=lambda l: l.strip().lower())
    return m[:body.start(2)] + ''.join(lines) + m[body.end(2):], added
P20 = [tuple(bytes.fromhex(x) for x in t) for t in json.load(open('patch20.json'))]
is_svg = lambda o: o.startswith((b'fill=', b'stroke=', b'stop-color='))
svg = [(text(o), text(n).rstrip(), text(a).rstrip()) for o, n, a in P20 if is_svg(o)]
# bare colour literals (QColor("#F8FBFD") in paint code) are not stylesheets: integration-points.diff covers them
is_bare = lambda o: o.endswith(b'\x00\x00')
css = [(text(o), text(n).rstrip(), text(a).rstrip()) for o, n, a in P20 if not is_svg(o) and not is_bare(o)]
for o, n in json.load(open('strpatch_mumu.json'))['extra']:   # AMOLED keeps StarDesk's own blue
    o, n = bytes.fromhex(o), bytes.fromhex(n)
    if is_svg(o): svg.append((text(o), text(n), text(o)))
m, a1 = add_to(m, 'kStyleSheetSwaps', css)
m, a2 = add_to(m, 'kSvgSwaps', svg)
open(TH+'/dark_color_maps.h','w',newline='\n').write(m)
print('palettes written; stylesheet/svg swaps updated:', cnt, '; added:', a1, 'stylesheet,', a2, 'svg')
