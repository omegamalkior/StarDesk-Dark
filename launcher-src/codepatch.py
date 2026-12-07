# Small code patches for StarDesk 2.0.1.283 (first located in 2.0.0.268; same fixes as the 1.6.0.166 codepatch.py).
# Every site is found by its instruction bytes (addresses masked) and must be unique; then the exact 2.0 bytes
# become the pattern. Each patch carries a group number: the launcher applies a group only if every pattern
# in it was found, so a jump is never written without the code it jumps to.
import json,re,struct,sys
sys.path.insert(0,'.')
from pe import PE
EXE=sys.argv[1] if len(sys.argv)>1 else 'stardesk/bin/StarDesk.exe'
p=PE(EXE); d=p.d
tn,tva,tvs,tro,trs=p.sec('.text'); T=d[tro:tro+trs]
N=[n for n,o,c in json.load(open('mumu.json'))]
def find1(hexpat,what):
    rx=b''.join(b'.' if t=='??' else re.escape(bytes.fromhex(t)) for t in hexpat.split())
    h=[tva+m.start() for m in re.finditer(rx,T,re.S)]
    assert len(h)==1,(what,[hex(x) for x in h]); return h[0]
def at(rva,n): o=p.off(rva); return d[o:o+n]
def tok(b,i,name): b=bytearray(b); b[i]=N.index(name); return bytes(b)
P=[]   # (old,new_dark,new_amoled,group)
G=0
def add(old,nd,na,group): P.append((old,nd,na,group))
GETTER=None
# --- remote-session tab bar: selected tab painted with kTextInversePrimary (2), hovered with kTextGray182 (221)
SEL=find1('40 53 48 83 ec 20 ba 02 00 00 00 48 8b d9 e8 ?? ?? ?? ?? 48 8b c3 48 83 c4 20 5b c3','tab selected')
HOV=find1('40 53 48 83 ec 20 ba dd 00 00 00 48 8b d9 e8 ?? ?? ?? ?? 48 8b c3 48 83 c4 20 5b c3','tab hover')
G+=1; o=at(SEL,28); add(o,tok(o,7,'kFillSolidWhite'),tok(o,7,'kBorderGray240'),G)
G+=1; o=at(HOV,28); add(o,tok(o,7,'kFillPanelBackground'),tok(o,7,'kFillSolidWhite'),G)
# --- Off-switch knob: ToggleSwitch's knob-fill getter (the one whose paint function draws the knob rect with
#     no pen) looks up a token by state; route that lookup through a stub that swaps kFillBlackAlpha153 for
#     kTextGray140. The stub lives in the int3 padding right after the getter.
cands=[tva+m.start()+7 for m in re.finditer(re.escape(bytes.fromhex('480f44d08b1432e8')),T)]
# the knob getter defaults to kFillTransparent (mov edx,0x27) on its first branch; the track border getter to 0x5f
knob=[c for c in cands if b'\xba\x27\x00\x00\x00' in at(c-0x50,0x50)]
assert len(knob)==1,[hex(c) for c in cands]
SITE=knob[0]
GETTER=SITE+5+struct.unpack_from('<i',at(SITE,5),1)[0]
# function epilogue: the ret after the site
import capstone
_md=capstone.Cs(capstone.CS_ARCH_X86,capstone.CS_MODE_64)
RET=next(i.address for i in _md.disasm(at(SITE,64),SITE) if i.mnemonic=='ret')
CAVE=RET+1+3          # leave 3 int3 after the ret
pad=at(RET+1,40); assert pad==b'\xcc'*40,pad.hex()
site_old=at(SITE-8,13)
site_new=site_old[:8]+b'\xe8'+struct.pack('<i',CAVE-(SITE+5))
stub=bytes.fromhex('81fa')+struct.pack('<I',N.index('kFillBlackAlpha153'))+bytes.fromhex('7505ba')+struct.pack('<I',N.index('kTextGray140'))+b'\xe9'+struct.pack('<i',GETTER-(CAVE+18))
assert len(stub)==18
# one pattern from the call site through the padding (the getter's epilogue alone is not unique in 2.0)
kn_old=at(SITE-8,RET-SITE+9)+b'\xcc'*26
kn_new=bytearray(kn_old); kn_new[:13]=site_new
c0=RET-SITE+9+3; kn_new[c0:c0+18]=stub
G+=1; add(kn_old,bytes(kn_new),bytes(kn_new),G)
# --- video toasts: fill token kFillSolidWhite (0x22) -> kBorderGray240
TOAST=find1('ff 15 ?? ?? ?? ?? ba 22 00 00 00 48 8d 4d c8 e8 ?? ?? ?? ?? 48','toast')
G+=1; o=at(TOAST,21); add(o,tok(o,7,'kBorderGray240'),tok(o,7,'kBorderGray240'),G)
# --- shared code cave: icon+text button colour stubs + the Mica dark-mode body
BIG=0x167950          # start of a 200 KB int3 run in .text
assert at(BIG,400)==b'\xcc'*400 and at(BIG-1,1)!=b'\xcc'
ITB_CAVE=BIG+16; MCAVE=ITB_CAVE+0x60
IAT_DWMSET=p.imports[('dwmapi.dll','DwmSetWindowAttribute')]
# Mica: tell Windows the window is dark (attr 20) and give it StarDesk's caption colour (attr 35) right before Mica
MSITE=find1('48 8d 4c 24 2c ff 15 ?? ?? ?? ?? 41 b9 04 00 00 00 4c 8d 44 24 20 48 8b cb 81 78 0c fb 57 00 00','mica site')+11
MRET=MSITE+14
msite_old=at(MSITE,14); assert msite_old==bytes.fromhex('41b9040000004c8d442420488bcb')
msite_new=b'\xe9'+struct.pack('<i',MCAVE-(MSITE+5))+b'\x90'*9
def ripcall(atv): return b'\xff\x15'+struct.pack('<i',IAT_DWMSET-(atv+6))
def mica_body(caption):
    c=bytearray()
    c+=bytes.fromhex('4889c6')                    # mov rsi, rax  (OS-version pointer; rsi is restored by the epilogue)
    c+=bytes.fromhex('c744242001000000')          # mov dword [rsp+20h], 1
    c+=bytes.fromhex('ba14000000')                # mov edx, 20 DWMWA_USE_IMMERSIVE_DARK_MODE
    c+=bytes.fromhex('488bcb')                    # mov rcx, rbx (hwnd)
    c+=bytes.fromhex('4c8d442420')                # lea r8, [rsp+20h]
    c+=bytes.fromhex('41b904000000')              # mov r9d, 4
    c+=ripcall(MCAVE+len(c))
    c+=bytes.fromhex('c7442420')+struct.pack('<I',caption)
    c+=bytes.fromhex('ba23000000')                # mov edx, 35 DWMWA_CAPTION_COLOR
    c+=bytes.fromhex('488bcb')
    c+=bytes.fromhex('4c8d442420')
    c+=bytes.fromhex('41b904000000')
    c+=ripcall(MCAVE+len(c))
    c+=bytes.fromhex('4889f0')                    # mov rax, rsi
    c+=msite_old
    c+=b'\xe9'+struct.pack('<i',MRET-(MCAVE+len(c)+5))
    return bytes(c)
MICA_DARK=mica_body(0x00323232); MICA_AMOLED=mica_body(0x00000000)
# icon+text button label colours: the "font-size:%1px;color:rgba(%2,%3,%4,%5);" formatter (only its style setup
# calls it) reads red/green/blue through stubs returning 255-x, so black labels turn white on the dark faces
fmt_str=d.find(b'font-size:%1px;color:rgba(%2,%3,%4,%5);\0')
assert fmt_str>0 and d.find(b'font-size:%1px;color:rgba(%2,%3,%4,%5);\0',fmt_str+1)<0
ICOL={c:p.imports[('qt5gui.dll','?%s@QColor@@QEBAHXZ'%c)] for c in ('red','green','blue')}
sites={}
for c,slot in ICOL.items():
    h=[]
    for m in re.finditer(b'\xff\x15',T):
        i=m.start()
        if tva+i+6+struct.unpack_from('<i',T,i+2)[0]==slot and T[i-5:i]==bytes.fromhex('b718488bce'): h.append(tva+i)
    # the formatter that loads the "font-size...rgba" string
    sites[c]=h
# pick the call in the function that references the format string
def refs_string(fn_rva,target_rva):
    o=p.off(fn_rva)
    for k in range(0,0x120):
        if d[o+k:o+k+3] in (b'\x48\x8d\x15',b'\x48\x8d\x0d',b'\x4c\x8d\x05'):
            if fn_rva+k+7+struct.unpack_from('<i',d,o+k+3)[0]==target_rva: return True
    return False
def fstart(rva):
    o=p.off(rva)
    while not (d[o-1]==0xcc and d[o-2]==0xcc): o-=1
    return p.rva(o)
FMT=p.rva(fmt_str)
ITB={}
for c in ('red','green','blue'):
    hh=[x for x in sites[c] if refs_string(fstart(x),FMT)]
    assert len(hh)==1,(c,[hex(x) for x in sites[c]]); ITB[hh[0]]=ICOL[c]
stubs=b''; cur=ITB_CAVE; G+=1; gITB=G
for site,iat in ITB.items():
    old=at(site-5,11); assert old[5:7]==b'\xff\x15'
    new=old[:5]+b'\xe8'+struct.pack('<i',cur-(site+5))+b'\x90'
    add(old,new,new,gITB)
    st=bytes.fromhex('4883ec28')+b'\xff\x15'+struct.pack('<i',iat-(cur+4+6))+bytes.fromhex('4883c428')+bytes.fromhex('35ff000000')+b'\xc3'
    stubs+=st; cur+=len(st)
assert ITB_CAVE+len(stubs)<=MCAVE
pre=at(BIG-36,36)
end=MCAVE+len(MICA_DARK)+4
cave_old=pre+b'\xcc'*(end-BIG)
assert d.count(cave_old)==1 and len(cave_old)<=255
def fill(body):
    b=bytearray(cave_old); s=36+(ITB_CAVE-BIG); b[s:s+len(stubs)]=stubs; m=36+(MCAVE-BIG); b[m:m+len(body)]=body; return bytes(b)
add(cave_old,fill(MICA_DARK),fill(MICA_AMOLED),gITB)       # the cave holds both, so both groups need it
add(msite_old,msite_new,msite_new,gITB)
# small round icon buttons: hover kFillBlackAlpha64 (0x30) -> kFillBlackAlpha51
HB=find1('55 c8 48 8d 4d c0 ff 15 ?? ?? ?? ?? 90 eb ?? 83 f8 02 75 ?? ba 30 00 00 00 e8 ?? ?? ?? ?? 48 8b d0 41','hover button')
G+=1; o=at(HB,34); add(o,tok(o,21,'kFillBlackAlpha51'),tok(o,21,'kFillBlackAlpha51'),G)
# acrylic tint: full opacity, kFillWindowPanel instead of kFillSolidWhite
AO=find1('ff c7 45 30 04 00 00 00 81 cb 00 00 00 90 89 5d 38 41','acrylic opacity')
G+=1; o=bytearray(at(AO,18)); o2=bytes(o); o[13]=0xff; add(o2,bytes(o),bytes(o),G)
AT=find1('40 53 48 83 ec 20 ba 22 00 00 00 48 8b d9 e8','acrylic token')
G+=1; o=at(AT,17); add(o,tok(o,7,'kFillWindowPanel'),tok(o,7,'kFillWindowPanel'),G)
# Mica backdrop off (DWMSBT_NONE) in dark themes
MS=find1('ba 26 00 00 00 c7 44 24 20 02 00 00 00 ff 15','mica set')
G+=1; o=at(MS,18); n_=bytearray(o); assert n_[9]==2; n_[9]=1; add(o,bytes(n_),bytes(n_),G)
# remote-session title bar: VideoContentTitle fills with kBorderCoolGray
V=find1('ff 15 ?? ?? ?? ?? 90 ba 90 00 00 00 48 8d 4c 24 40 e8','video title')-1
o=at(V,21); assert o[8]==0xba and o[9]==N.index('kBorderCoolGray')
G+=1; add(o,tok(o,9,'kBorderGray240'),tok(o,9,'kFillWindowPanel'),G)
# "Add devices" panel (all_device::UserHelpGuide::paintEvent): the rounded rect is filled with QColor(255,255,255,255)
# (red, green and blue all come from edx). Fill it with the card surface instead, so its white text shows.
M_=json.load(open('mumu.json')); A_=json.load(open('amoled.json'))
SURF_D=next(c for n,o,c in M_ if n=='kFillSolidWhite'); SURF_A=next(c for n,o,c in A_ if n=='kFillSolidWhite')
assert SURF_D[0]==SURF_D[1]==SURF_D[2] and SURF_A[0]==SURF_A[1]==SURF_A[2]
UH=find1('c7 44 24 20 1a 00 00 00 45 33 c9 45 33 c0 33 d2 48 8d 4c 24 48 ff 15 ?? ?? ?? ?? 48 8b d0 48 8d 4c 24 38 ff 15 ?? ?? ?? ?? 90 48 8b d0 48 8d 4c 24 30 ff 15 ?? ?? ?? ?? 90 48 8d 4c 24 38 ff 15 ?? ?? ?? ?? c7 44 24 20 ff 00 00 00 ba ff 00 00 00 44 8b ca 44 8b c2','help guide fill')
o=at(UH,84); assert o[76]==0xba and o[77]==0xff
def grey(v): b=bytearray(o); b[77]=v; return bytes(b)
G+=1; add(o,grey(SURF_D[0]),grey(SURF_A[0]),G)
# Remote terminal window: TerminalMainWindow::paintEvent fills the window with QColor(255,255,255,255) under its
# (already dark) gradient, and its content page sets QPalette::Window to the same white. Both -> kFillWindowPanel.
PAN_D=next(c for n,o,c in M_ if n=='kFillWindowPanel'); PAN_A=next(c for n,o,c in A_ if n=='kFillWindowPanel')
assert PAN_D[0]==PAN_D[1]==PAN_D[2] and PAN_A[0]==PAN_A[1]==PAN_A[2]
WHITE='c7 44 24 20 ff 00 00 00 ba ff 00 00 00 44 8b ca 44 8b c2 '
TW=find1(WHITE+'48 8d 4c 24 68 ff 15 ?? ?? ?? ?? 48 8b d8 48 8d 54 24 48 48 8b cf ff 15 ?? ?? ?? ?? 4c 8b c3 48 8b d0 48 8d 4c 24 30 ff 15','terminal window fill')
TP=find1(WHITE+'48 8d 4c 24 40 ff 15 ?? ?? ?? ?? 4c 8b c0 ba 0a 00 00 00 48 8d 4c 24 30 ff 15 ?? ?? ?? ?? b2 01','terminal page palette')
for site,ln in ((TW,30),(TP,40)):
    o=at(site,ln); assert o[8]==0xba and o[9]==0xff
    def g2(v,o=o): b=bytearray(o); b[9]=v; return bytes(b)
    G+=1; add(o,g2(PAN_D[0]),g2(PAN_A[0]),G)
# Dialog scrims new in 2.0 (port-forwarding PortMappingOverlayFrame::paintEvent and the remote terminal's
# terminalDialogOverlay stylesheet) use the border token kBorderBlackAlpha77, which is white 30% on dark: the
# window brightens behind a dialog. Use kFillBlackAlpha77, the dark themes' scrim (black 50%), at those two sites.
SC1=find1('33 d2 48 8d 4c 24 20 ff 15 ?? ?? ?? ?? ba 5a 00 00 00 48 8d 4c 24 30 e8 ?? ?? ?? ?? 48 8b d0 41 b8 01 00 00 00 48 8d 4c 24 28 ff 15','port mapping scrim')
SC2=find1('b2 20 48 8d 4c 24 38 ff 15 ?? ?? ?? ?? 0f b7 18 ba 5a 00 00 00 48 8d 4c 24 58 e8 ?? ?? ?? ?? 48 8b d0 48 8d 4c 24 40 e8','terminal scrim')
for site,ln,i in ((SC1,28,14),(SC2,36,17)):
    o=at(site,ln); assert o[i-1]==0xba and o[i]==N.index('kBorderBlackAlpha77')
    G+=1; t=tok(o,i,'kFillBlackAlpha77'); add(o,t,t,G)
# Badges drawn over the device's desktop picture (IdleUpgradingButton, RemoteBootLoadingButton and its sibling):
# a kBorderBlackAlpha77 pill with white text/border. The picture is the same in every theme, so keep the light
# look: pill kShadowBlackAlpha77 (black 30% in all themes), text/border kTextInversePrimary (white) instead of
# kBorderWhite (grey on dark).
BADGES=[('ba 5a 00 00 00 48 8d 4d 2f e8 ?? ?? ?? ?? 48 8b d0 41 b8 01 00 00 00 48 8d 4d f7 ff 15 ?? ?? ?? ?? 90 48 8d 55 f7 48 8d 4d e7 ff 15 ?? ?? ?? ?? 90 48 8d 4d f7 ff 15 ?? ?? ?? ?? 44 89 74 24 20 f2 0f 10 15 ?? ?? ?? ?? 0f 28 da 48 8d 55 1f 48 8d 4d e7 ff 15 ?? ?? ?? ?? ba 02 00 00 00','idle upgrading badge'),
        ('ba 5a 00 00 00 48 8d 4c 24 70 e8 ?? ?? ?? ?? 48 8b d0 41 b8 01 00 00 00 48 8d 4c 24 40 ff 15 ?? ?? ?? ?? 90 48 8d 54 24 40 48 8b ce ff 15 ?? ?? ?? ?? 90 48 8d 4c 24 40 ff 15 ?? ?? ?? ?? 33 db 89 5c 24 20 f2 0f 10 15 ?? ?? ?? ?? 0f 28 da 48 8d 54 24 50 48 8b ce ff 15 ?? ?? ?? ?? ba a2 00 00 00','remote boot badge 1'),
        ('ba 5a 00 00 00 48 8d 4d 27 e8 ?? ?? ?? ?? 48 8b d0 41 b8 01 00 00 00 48 8d 4d df ff 15 ?? ?? ?? ?? 90 48 8d 55 df 48 8b ce ff 15 ?? ?? ?? ?? 90 48 8d 4d df ff 15 ?? ?? ?? ?? 33 db 89 5c 24 20 f2 0f 10 15 ?? ?? ?? ?? 0f 28 da 48 8d 55 07 48 8b ce ff 15 ?? ?? ?? ?? ba a2 00 00 00','remote boot badge 2')]
for pat,what in BADGES:
    site=find1(pat,what); ln=len(pat.split()); o=at(site,ln)
    assert o[1]==N.index('kBorderBlackAlpha77') and o[ln-5]==0xba
    b=bytearray(tok(o,1,'kShadowBlackAlpha77'))
    if b[ln-4]==N.index('kBorderWhite'): b[ln-4]=N.index('kTextInversePrimary')
    G+=1; add(o,bytes(b),bytes(b),G)
# ui_kit::ToastWidget (main-window toasts, e.g. "You're already on the latest version"): the frame is the
# nine-sliced picture message_box_bk@2x.png and the centre is filled with kFillSolidWhite. In the light theme
# both are near-white; on dark the picture is the dialog surface and the centre was a lighter block. Fill the
# centre with kFillAlmostWhiteAlpha250, which has the picture's surface colour in both dark themes.
TW=find1('33 d2 48 8d 4c 24 30 ff 15 ?? ?? ?? ?? ba 22 00 00 00 48 8d 8d b0 00 00 00 e8 ?? ?? ?? ?? 48 8b d0 41 b8 01 00 00 00','toast widget centre')
o=at(TW,39); assert o[13]==0xba and o[14]==N.index('kFillSolidWhite')
G+=1; t=tok(o,14,'kFillAlmostWhiteAlpha250'); add(o,t,t,G)
# The same frame-plus-centre construction in two more places (found by tracing every themed background
# picture; neither could be opened on a Free account, so these two are by code analysis):
#  - the File Transfer window's path dropdown: file_transfer_combo_view(@2x).png + kBorderAlmostWhiteAlpha250
#  - the secondary-screen message box: virtual_display_messagebox_bk(@2x).png + kBorderGray243
for pat,i,ln,old,what in (('33 d2 48 8d 4c 24 30 ff 15 ?? ?? ?? ?? ba a0 00 00 00 48 8d 4d 58 e8 ?? ?? ?? ?? 48 8b d0 41 b8 01 00 00 00 48 8d 4d 48',14,39,'kBorderAlmostWhiteAlpha250','file transfer combo centre'),
                          ('33 d2 48 8d 4c 24 30 ff 15 ?? ?? ?? ?? ba 9b 00 00 00 48 8d 8d b0 00 00 00 e8 ?? ?? ?? ?? 48 8b d0 41 b8 01 00 00 00',14,39,'kBorderGray243','virtual display message box centre')):
    o=at(find1(pat,what),ln); assert o[i-1]==0xba and o[i]==N.index(old)
    G+=1; t=tok(o,i,'kFillAlmostWhiteAlpha250'); add(o,t,t,G)
# The home-page ad banner (new_ui::BannerPageWidget::paintEvent) draws a picture from the server and then a
# shade over it for the white caption: QColor(0x66,0x66,0x66,0) at 0 and 0.3, QColor(0,0,0,0x80) at 0.7 and 1.
# The picture is light, so on dark it is the brightest thing in the window. The picture can't be themed, but
# the shade can: make all four stops black and stronger (still lighter at the top, so it stays a gradient).
BN=find1('44 89 6c 24 20 ba 66 00 00 00 44 8b ca 44 8b c2 48 8d 4d e8 ff 15 ?? ?? ?? ?? 4c 8b c0 0f 57 c9 48 8d 4d 10 ff 15 ?? ?? ?? ?? 44 89 6c 24 20 ba 66 00 00 00','ad banner shade')
o=at(BN,0x90); TOP=bytes.fromhex('44896c2420ba66000000448bca448bc2'); BOT=bytes.fromhex('c744242080000000')
assert o[0:16]==TOP and o[0x2a:0x3a]==TOP and o[0x59:0x61]==BOT and o[0x88:0x90]==BOT
def shade(top,bot):
    b=bytearray(o); t=bytes.fromhex('c7442420%02x0000004533c94533c033d2'%top)   # alpha; xor r9d,r9d; xor r8d,r8d; xor edx,edx
    b[0:16]=t; b[0x2a:0x3a]=t; b[0x5d]=bot; b[0x8c]=bot; return bytes(b)
G+=1; add(o,shade(0xa6,0xcc),shade(0xcc,0xe6),G)
for o,n,a,g in P: assert d.count(o)==1,o.hex()
assert max(len(o) for o,n,a,g in P)<=255
print('code patches',len(P),'groups',G)
for o,n,a,g in P: print('  group',g,len(o),hex(p.rva(d.find(o))))
json.dump([[o.hex(),n.hex(),a.hex(),g] for o,n,a,g in P],open('codepatch.json','w'))
CL=max(len(o) for o,n,a,g in P)
pad=lambda b: ','.join(map(str,b))
with open('codepatch.h','w') as f:
    f.write('#define NCODE %d\n#define CODELEN %d\n'%(len(P),CL))
    f.write('static const unsigned char kCodeLen[NCODE]={%s};\n'%','.join(str(len(o)) for o,n,a,g in P))
    f.write('static const unsigned char kCodeGroup[NCODE]={%s};\n'%','.join(str(g) for o,n,a,g in P))
    for nm,k in (('kCodeOld',0),('kCodeNew',1),('kCodeNewA',2)):
        f.write('static const unsigned char %s[NCODE][CODELEN]={%s};\n'%(nm,','.join('{%s}'%pad(x[k]) for x in P)))
