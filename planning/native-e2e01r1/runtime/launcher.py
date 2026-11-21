
import argparse
import json
import os
from pathlib import Path
import sys
from types import ModuleType

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
BUNDLE = HERE / 'polygon-capsule.zip'
LOADER = HERE / 'polygon_capsule.py'
sys.path.insert(0, str(LOADER.parent))
from polygon_capsule import BASE, FIRST, load, load_base, need, use_selected, sha, read_regular

BASE_PATH = REPO / 'evidence/nativejournal17/candidates' / BASE


import base64,zlib,types,ctypes,struct,plistlib,subprocess
from functools import cache

@cache
def host_receipt():
 raw=zlib.decompress(base64.b85decode(HOST_RECEIPT))
 need(sha(raw)==HOST_RECEIPT_SHA,'HOST_RECEIPT_SHA')
 value=json.loads(raw);root=REPO
 need(value['status']=='COLD_OBSERVED_NOT_EXECUTION_AUTHORITY'and value['writerAuthorityGranted']is False,'HOST_RECEIPT_SCOPE')
 p=subprocess.run(['/usr/sbin/diskutil','info','-plist','/System/Volumes/Data'],capture_output=True,timeout=5,check=True)
 volume=plistlib.loads(p.stdout);boot=subprocess.check_output(['/usr/sbin/sysctl','-n','kern.bootsessionuuid'],timeout=2).decode().strip();h=value['host']
 need(volume['VolumeUUID']==h['volumeUUID']and boot==h['bootUUID']and root.stat().st_dev==h['device']==Path(volume['MountPoint']).stat().st_dev,'HOST_CURRENT_VOLUME_BOOT')
 for n,row in value['legacyCompressedCurrentObservations'].items():
  p=root/n;data,s=read_regular(p,2*2**20,immutable=True)
  need(sha(data)==row['sha256']and host_file_identity(s)==row['currentIdentity'],'HOST_ORIGINAL_REENROLLED_BYTES')
 return value

def host_file_identity(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_blocks,s.st_mtime_ns,s.st_ctime_ns,getattr(s,'st_flags',0)]

def current_locks(original):
 receipt=host_receipt();rows={r['path']:r for r in receipt['locks']};out=[]
 for expected in original:
  need(expected['path']in rows,'HOST_LOCK_FINITE_PATH')
  actual=rows[expected['path']]
  need(expected['dev']in(receipt['historicalDevice'],receipt['host']['device'])and {k:v for k,v in expected.items()if k!='dev'}=={k:v for k,v in actual.items()if k!='dev'},'HOST_LOCK_ORIGINAL_BINDING')
  from aeris_runtime.fence_component import observe_lock
  need(observe_lock(actual['path'])==actual,'HOST_LOCK_CURRENT_FULL_IDENTITY');out.append(dict(actual))
 return out

def current_charge(path,value):
 from aeris_runtime.artifact_storage import artifact_charged_bytes,_darwin,_AttrList,_checked
 if not getattr(value,'st_flags',0)&32:return value.st_blocks*512
 row=host_receipt()['legacyCompressedCurrentObservations'].get(str(Path(path).absolute().relative_to(REPO)))
 if row is None:return artifact_charged_bytes(path,value)
 need(host_file_identity(value)==row['currentIdentity'],'HOST_COMPRESSED_CURRENT_IDENTITY')
 fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  need(host_file_identity(os.fstat(fd))==row['currentIdentity'],'HOST_COMPRESSED_FD_IDENTITY')
  lib=_darwin();head=ctypes.create_string_buffer(16);need(_checked(lib.fgetxattr(fd,b'com.apple.decmpfs',head,16,0,0x20))==16 and struct.unpack('<4sIQ',head.raw)==(b'fpmc',8,value.st_size),'HOST_CURRENT_COMPRESSION_HEADER')
  out=ctypes.create_string_buffer(12);attrs=_AttrList(bitmapcount=5,file=4);_checked(lib.fgetattrlist(fd,ctypes.byref(attrs),out,12,0));length,amount=struct.unpack('=Iq',out.raw)
  need(length==12 and amount==row['currentAllForkBytes']and value.st_blocks*512<=amount<=2*2**20,'HOST_CURRENT_ALL_FORK_CHARGE')
  need(host_file_identity(os.fstat(fd))==row['currentIdentity']==host_file_identity(Path(path).lstat()),'HOST_CHARGE_RECHECK');return amount
 finally:os.close(fd)

def current_artifact_union(root,*,deadline_check=None,allocation_observer=None):
 from aeris_runtime import candidate as c
 namespace=dict(vars(c),artifact_charged_bytes=current_charge);fn=types.FunctionType(c.allocated_artifact_union.__code__,namespace);fn.__kwdefaults__=dict(c.allocated_artifact_union.__kwdefaults__)
 return fn(root,deadline_check=deadline_check,allocation_observer=allocation_observer)

def current_product_validate(value=None):
 global HOST_INPUT_ORIGINAL
 if 'HOST_INPUT_ORIGINAL'not in globals():
  from aeris_runtime import product_inputs as HOST_INPUT_ORIGINAL
 p=HOST_INPUT_ORIGINAL
 text=Path(p.__file__).read_text();anchor=' from .candidate import allocated_artifact_union\n';need(text.count(anchor)==1,'HOST_GRAPH_PHYSICAL_ANCHOR')
 text=text.replace(anchor,' allocated_artifact_union=current_artifact_union\n');namespace=dict(vars(p),current_artifact_union=current_artifact_union)
 code=next(c for c in compile(text,str(p.__file__),'exec',dont_inherit=True).co_consts if isinstance(c,types.CodeType)and c.co_name=='charged_artifacts')
 namespace['charged_artifacts']=types.FunctionType(code,namespace)
 namespace['discover']=types.FunctionType(p.discover.__code__,namespace);fn=types.FunctionType(p.validate.__code__,namespace)
 return fn(value)

def current_base(path):
 from aeris_runtime import candidate as c
 host_receipt();raw=Path(c.__file__).read_bytes();need(sha(raw)=='aeaf619cf172cfecf3e887ac7717985220d1d7a2f93e80dcc22a44fbea7a4777','HOST_FROZEN_BASE_VALIDATOR')
 raw=b'def load(path,expected_sha):\n'+raw.split(b'def load(path,expected_sha):\n',1)[1]
 anchor=b'  from .product_inputs import validate\n';need(raw.count(anchor)==1,'HOST_BASE_GRAPH_CALL_ANCHOR')
 raw=raw.replace(anchor,b'  validate=current_product_validate\n');namespace=dict(vars(c),current_product_validate=current_product_validate)
 code=next(x for x in compile(raw,str(c.__file__),'exec',dont_inherit=True).co_consts if isinstance(x,types.CodeType)and x.co_name=='load')
 return types.FunctionType(code,namespace)(path,BASE)

HOST_RECEIPT='c-qZeYm-~Yas8fOk=oC@<~+K4y7`SFsYsQS<<i4R%9T>hQ-r<Tr2$Y5<MMycndK6=D_bBytSyTY7YjhQ@AR4OK4+%q{`n%;?d^K=%{H&My<I#V`FhhYFY@*E7po0ES=D^~*}HAuJb#sMepq~?zFn{T&Gy;#^|SSMHE@}`uU$Ni;!<MK%Zrg$*S-Bm&zt^rA8&8k{Wlywx?R7{+l!|cxvy87t5>(1?bW*XoAvGW^=n-A>dpH0&Fv;%U)`2XU;mi5tJ|B4%ZpdLn|jfIT-AQ@)JsY!M8Ev(x3|}CU-$36`|`zq=FQi=-mcr?&Zn`9r+>aEx3}B*9oz-Kl$XzyKfijxpS`#uCV!=$y`U@mT<N8~F!_uH*4qP{!7eXe-@d(>!+7$|yUn)0e)8V(=E;k^&G;XF+}#Mi6G^>$p7cuSnZk$<S1O9XQvA$bK7UT}v*#CoxxBdUKjixE`R(gB>%Q6a_WZr4zuG%uGjAXF()vy9PfFkB&Fb~l>So)2SZBcK{F9n*+N$A~%@YgMVwEne!)L{>Q9~M>wAx55aPu{nWE72+Gq<4>Ysj8_C{k#DtzZ3q0~BC;5B}%3>p$GX8i<qZCdQYzx$SEE?&9h1cJA`dJiFxVGDauv(q9VWt}aP0eX>YSV-S4gExGx1yr(M6-pJu&uX-87|16RI&8v5t`SaiV-Vo-(PYoS1gX_JYW4(RxliBsv&Gow%t1<d|I{M=2cKsIfXY(otOoyizPSnGXx%w`_TkmyHa^7oqBQ|ZsTsT@wHd^k<spR28?>*p+81e*rhvJ--ZIyrU53mcRS;^+5##UT4bID5_17>4vSvgh8rMS+SVslMvb*0CWGj645IvP8b6h4X_nFYVYE`=oilI6WqV}vspcWQ>0JM1XIBS9otIsv<-p+jaq9Xm=AdZKRHg5^<1j?}tuafo<dGUw!Y%o~Y5#Nr|qOhT^1NNjZfSJ=Jk`Fi{6YW1diw?t686w4%O7zQW-un>2F!J!&Cbrz{U6^8)CsDjU9cx$eAvTl7mI)Xm!5rj*_-nD_vId#YoQD}jns1W`Od>Vo~Lx;?KI)a%o*=uDhcmZF<)Jl;QfuvPx&E<sDA=asJZWadc%r2;=EJ;lN3c=Op_8M;Xw1lq~t8FGiR_|M@CHfeKI(P$VR?Wtcfe}?NrFV@5rfVK-nfnOKMEqFr#YF%br=4HLBd<BdkV)tPe904;i*h1-aTkC;Z|2kCt6DT7S4IRtu-2=ee>Wa7%WnjdE;Mc?i9>D_0(>h<E)=*oRDJ;8>(yq1y11`^ULI7y?tBleG7qYriQ$>x5R+6e2TMV`7nDY6+0v+`a%xeLWpl1560RN#VnnLaBS3T_dk|5K?ead}$lwbfQB7iSn)V<@VM7fQM<;=}H+0C%88KL6VN38giV$XfM0s)}2OXh<4Aka*M!eTPig<2CtmsI@m7Q_S;Q@#@;5I+@-`~Dn-{fnbmH@g;T$0NI8iV;Ku0$7;a$`rnRT{a3R**ki>YW2Buy4sLY*TPKgvX9Tg#R8ucF{hB2U7r83>R}i>0bhf7&KzD69N2S=#ZH+08CtkyMqs-wlpZaIngX=je|5wtCckM+KGm*9rHT^1uJ1xYo#6wU`Pe<H00<gJ&WZQSsPQq1PrZ}5ipd9@$>)(42!)*<k^uVW_IJ~2o$6`_b~u1z?pj<<B?lj#1D7p+e9ew$V(wks(cqP<nRYvJw*qv>j{bUp{aw0J{?2}wQCPbsrl%UB-p@X5FNpD^j1)ALp0YMU`xrD7{M$&pa!Yd*wV2ef^ZH4uSM=0PzfP|)8?iMOnn2<Q&3y&36bauifo`P)T>jJ+~JTN9yyJIJuPY>s4#uVZw$VH%rJwWJTIcq!Ox7zeOeSQ3>`9aMikEU1riF?1-799;-GZp&{Fmc7GGLzqa##CaYC^dF3}3rUWzrbcr1W4r3usu$Pp2!bk|X#CZs`T2x=i}>!=hkGu>zavkw&H(Bn+i$uD{BVE~b!y?i_h8JFBgp$1{RkoVdlf#T0B=Yuj)+C^bvRTB~CPKv^%se^_-9mI~B)1a9L(q(I)ekikqk~Gzif#jGJxP@y98I%+XLs2X75@HdlFx#;pa>^NbD2?XLS7c~VyDU=zRvyVv^D^d3&VI5~8XbBGLJ{_S$7k}WQAify+y$9Ibhur3faQ}0kU5P2@BTf+3i1I%6@r}~4dFvWhs=CBfZD+s8cGrnfpZZ8lWBl0`Z3jJL)HLQ1-~c5Fz^*4#VbVs!dHI$!vOqazWU+gR0e)_$G{gqFbw>hiR^L*)$}V~38&y?4<E{jgC@9x;}rOIh7OrIBmO{-;jmFqqANVby$xR~WPa%-b&&lwVg}{cEIDRm(#c0{W<7POwtpCW8(bA8?p8j(U%v$|ukqVWTi>qQuim^nYklp`(fmPp$4g|LNFNry?p^KRX3W<mqR?DQ62(qKbZ6+0nKO7zHxobC%&3kO84d=H9fDs9)0ppeDDvj;YbIY&;VtKZEMTQHa=$R5n@!(tp1fJT>DQ~9e)XsIYTMUWZ&o*(!;wqu_$Ztc?;;m^HZuNx000Pe(A|5%@g#f*5)k^+aNZd@WaiUxPTdjb;7m&bwqX*Ju7*Tgf$-2VTp`B{hqq}FsKf#Vq5;AM^!lFz=k;xSTenxMn>TN_SM~aK^LG7_6zwG{9Rsxb9nc^XG|_vA0KyD1d;xUu3H*bmdOQW_y`ckU&RFw7!maSCR*qvpPgbO~I7$tKVj8O-B#?uEzSP7vvQfy2cpw2X`U?ZS=S_!_^s!}^c$cKvGg9ZndI&<Q5#)4{q~}_VIAwPlraME2%zQeg!Bb7ZH4GXvS<gjm<b6=!+G|NDtwXx_Zn0J^L0aq`|N4PyQ@Q=Zn7;1YjO*v`%iH!t-yTBt=x7z&Aqy%Z@h4%#bA=@)T_9^v0s=wiPeXQR=#ZH+qBT{YTQ@&?BB|P3F%OvpWjLHx=>BS>@W^3Q*HME<>fS^v?oCmUe_3ST8}#WQqydHNC`jWD(txaL`1^sc;V=regjDD9vWmtNA^l+JkeM?$a>%Kdd8uK8O3xmQ7?WfeB|kT*LIb60nmYhx4-O6P?1Q)BMM{xh7Sj6?`~7>v&K?C?_B&`{84iEwbCBZ5DbWI2LJ9^Kw-ce=8#-X-3}~wr3dp(x3An+dbM-d5Aq{F7^m*jza+8wPWym5>xk24&<l;c#%0CCR_rE_1vT>h>ql<s-a&kUE%Px@hGXID_Q3mY|9We9h$g-b7J8}ypTWc-i6=ba&V84!N?vF(U7$s!XU-05oO3tRW)5x%WG_pOSAVU&M>f~9GzevG3Mv|`CG8fjAav+p$vV_~wz$oW37eDp*)xo2ecWK`zk}O2st@x-j@F1kvAb7Q0-VG+0n{wjv?#|F5GiNL;NkOf|9cn3MIKu?)v6a-C#|`ArCxFBInjCfLR!FpvV)wrLxzutrfHKvc3nkSiX)tw~dvdj__)3Ml!=#{OO)GWCrra>sN9#VO21+LSsGBVKj<>YjWTCLw`*6Y`8Hya{6pG{r2yq2T4y4hYv|GJ2b<of`%S)D!JQETt0~&UQJdsA6xi0u<1AuBzV~|>{&?`CRDz)cS5Jr478v+)yStuZ@AXOLWqXvG(g2GIt88}4)V@)nA5&_d}WpEJ$GWeX4!P>DP5(aPth?x1b1JOV#<E6g$EGDTzV0x!B1Nt3=LE&^wV1oV>2p5J9nK_5f&LZ0^W>6dO9|WFuajpVY-^OrUU2UbhR;SJlxG70Uh$WDd5{};LM40<gF(WZ!rWkUyVzy)#I%lwE!(>5FQ*GJq0(OvV$f-=liXnd=3!piW@sDq^AXD$ts5eB`TqltGy$`zUIbui!|6Xg}Z?d=)F+DiMQ#M(arVbi9V@XgtV`im_!H+U&YGx_cQXW0{(nl-`vf)PqRi+t)EZN0|5*j0H9}i-w1o_%yDk+uO{=+R5u;o^ueX{ezAq0^DDrSmLy^3)K)+(8Ee*C_>MbBh{8+Q$H3{mQ#93k$-N55?QnJa0QqMp|Fvomza%o%Ha6}qF&oqY<S#yqHwB8e3LRF|swxrZE!cNzJWC+BHU9>{EA?w1`Og}KZwo{XRPKQk;~;?4C!mlOHUNa88@5ddxBO2PYr8|ky#2#yH#@oQmR)IzV*;rAs<W}A-2+3O)9X;};Bntb3GPOODHQwI&5(LBipkU;+&k{Ki^N(scIHKQu7&}ajdtAo3=U<}_66wHEzQUH1isUHpED4;UUT8xd=03Z*j4Z>WMTH*LkU6H`86juTxcPs8AW;b#zT8{3W#O&fDq7VdgL1<i1hzFDVDs{KxfxHP~KzmAx+JX1uR9mNDxU_W0&Zk3&Kp%>%>FV4#9eFmt;tpKS-3TcR0?&k@;GiN*xl2e$r^tlJeyGPsw;Y%&pf0GQJ`1ww@U7e6AgH)V1FpJqXFg~{#vZ*TEe_S$_gWB+u|Iw_<VDK?vPxJKsW=^MjB6>!Wi`a)L!LfiHT@^14jTG&5Mz(bbL$RitrE&>_thGW*}w>;0pd|2=&0pX0U0yg44PFCguS@PN5`QV4FyWb&5#j^XeLadju`~)1XW=Ii7Er?8I&O-9x;&y#%4(6{rLV#)YEW8_ZB$uqI(Nja;|*JJ>N&wBYYI`xnsWvQ6U3lZr7)i`bHL}4jMWm5)+7wr8FS4&1%XKaS)-gb9GWfs#>`YftGj8b3}3ljg1043!+qyUX!x|hU9z^j_?Qjksu5yFh&VBBbuoohdM35tVYw>>y?JoEHitvJa!8nsVpjDob-Pu+Stu=0}%o|8pTBm9y|nA%IPE!m!=LHIz!@vCAJaf@@fxvamKZ3f=A(w6s6aIphVOo(?%c}Ax6Mep%1AVm!l)GU`h-(*JBMC8seT}HJ=%^&r{{ms?CBtYC~ecEXiPO)dsjupUb%E@zd!d63uH`X1TeK4Jif3hTxa!l)^mF<MqUJx-)gq(5Hhq56*PSDBQ^R^Na=&5?qVO9D{@le#kHYNST6E1s@I}bOYh)e(2HbG&P_!P-s1uIP-RH5Y4ENZD^~JYBkhcCd9uJZsKL0PXWN4T^pwy$U3&0nRPENWG=_-+Kidt3xcGd$6%J-%y<hqLQiZ*-x)e&=F<VhWbaUhE%wlnw_GWiBhp-~5dNM*Y_o4kMvz{{Y)EQIrM+cFA@gAz-3Z&7M_q+9jEHtcNo;+V0T7vaNXzx)y<#R7j-WS_7;`UT3Y8C)8XY~lxKLXzwE21dYRCC$_B$F_f;fJ#(B>1FsE?<Ki@m9XhR#@M%a{+)Jz%0Bg<zeKr0^m*1vska2!@CXRtEwEL5G<1eXdPA+`wEX&&Pt;qaWU-Y^{UEAmFBf2Bm4G1-w%lDrB3bk;_0?jKeh>qn230$f-Pj6z&(=5~V=<@VGm%h^PxQH7%piyZ34S#3=k==#ZH+_A44hLq+23r9kpYOm4J!1SgGzC=^P46wVc;FcBg()mVy0P1ivXOh-%nVGtCPY?fY4+@MfMp${jGQ9nAAM@HeWk!NLaBgx#t?{S_os<o%bJlA@+4`lmVh#H*Yz99~Q0`ct#A;-LE)1h!jK+=g@i917w%$y<b=gB;<LPyAD=1U{rM8E@igaKj!HNc91%ySI|3}kKy;eAN)X4xIzk2P6}6&I*^)fVzlo_#==2+5@}MSmPU=gQ*hEW`8c$UM8$N}oqj9{)T6@!~vzlHWJ_<FjB>MMR3c+;9TBBUCMS;)WCN&J+B+nKPEUhbt9C%OeIrQ;;u1oySWvQ5!zwhTD(|%3tT{km_=W+Yyw|Upbf_-N}4ge&6eM^F*U^Rpezb&o*&Go-7R&wbkyp#0;uik*}rr$_j1j!5`9aA<vtv`TTCG9l@UxJ)mgr+MH%gC@7qydG=}_dJsV_IaIV0JLF`yi~sXx&d?F(dh%4{=B_S?7qkINsm^ZpGS47a)B$fcdwaUqI_CZ|rUoYGC<fghLa|(k&TL`@VMwxUVx_e2F7@~Zg)lqtEiT=RH=|4GlqS}tp+jcQK<->mo`@WZ8W(}s?4gtxe8cp}gDCkpAp3Glo@+-I7g0zJOq;pUJmn+XJOOlOpWAe(F1u3M_6=xoY4pYk%w*SQevh0aA(a!6(|uR!&zd>o^wqhZe2CnSWA(p2KG>HpqmxH&1^WjB5~tZ!4j?X)`)uHFc+VQHJ$E3XKNAFCK~2?+N#y?yn@Nj07eFC)hr2lic-3Qirr?(kaS-yexh2LEH<NaC?tqyykSnHhs~J@^f<+Q_2uU%p`q{3C4|_+r#Wd<{0k8~OBsGC9>V&sF%$E3hy+VwJ2NVT>)BqSPz$WGgm?nX1BHebYLH%3}?*_s<H$;#_(%i*uN#?%4h<kkK9z1^|$o{bk_##K1%5$DLT|gHmsh1O_`rgnXGiNMaW4;%J+kBu2SRcXw0L@(~aFfPv4Cn-?kc?=Y>#iA`Z$3UlB_KfH@(0kpKU%Tb<{!G}C45<#eHjWJg0kunRK*-ZdalofA+xaw%5k24RBlQn8HPvHY@nv$_%+XC;nPJ&4E$<~$12P-WHkNjG(3nrr^pV@pR|9pFm%Yw8C~BEQd_DEcwt>DK;#5RC#N;cR;N+Lr+_@xK{3JA{d}5Gj>GfZe?`um4?4Q7e}MCT_vedp|8jD@+5h+JS%>BmiDq!mo*)#>F!@C5KQ14?w7R*)uZVy19%bR;^=-qw#(1}#_xf*NDNfRUd2w^Sy7>b>yS#Xlx3A_SoW6r6P+vDsUflla=K40b&68(e{_D2aS2wFazP;~QeDdJ2OY7?Vlh^a1Kf6xytM{Gc``@oSeqaA;j_?8=T>T&J(Ea7|BZCeCh8i%)aB$F5*L-Bq^GXp+B=BPndfl(*bG@$a8#b@*A3_!Q$?*dP19!nVdXhl18R>5iRA(O|7~6q??yuw>D?cu}`l#s6Tb(1ATY|H};?STud~DEnS3>pkk^Uj*Uak9^yjtTc$B$TN`(&{BECLS&^)n-$4R3P|_|S-VSDGid!{Y|Aghz$>?p9eqZ<3pbGY$?~KRW1nCFF5R_V<K&^XhiJ{o`9mj<60tMHt26&H5G>-S+nR>bh@!i>r>+e6XI6tQg|^&hBS7?Kkhcxxbu8;TB&*_5Sds=O60oH(xya(2$T#LE`$zqaY&`$ln?WX$~bYfDcoPj(cw2*Y3OIfb2)b=D|>5Y4c9EdHWV#yLkT9f4unqtIxi9`SovKzWDyvUw!-i%l~@${JU?z{OZ@=Kl|?6FTVQv%WwaCKAsP5o6i-TzI@Lip1s||2dLfuw$3;E2O|FEU;ZC@|HIb'
HOST_RECEIPT_SHA='cc1d66f6dbb42b37e3a6d87eefe6442ffe1b3db57d2655ded21fba35090abb04'

def run(path, digest, *, writer_authorization=None, on_received=None, guardian_role=None, probe=False, requested_role=None, raw=None):
    path = path.absolute()
    need(path == BUNDLE and path.resolve() == path, 'ZIP_EXACT_CANDIDATE_PATH')
    need((writer_authorization is None) == (on_received is None), 'RECEIVER_REQUIRES_CONTINUATION')
    os.environ.update(AERIS_REPOSITORY_ROOT=str(REPO), AERIS_CANDIDATE_DIR=str(BASE_PATH),
                      AERIS_CANDIDATE_SHA256=BASE)
    sys.path[:0] = [str(BASE_PATH / 'source'), str(REPO)]
    base = load_base(BASE_PATH, linux_ap=raw is not None and raw[0] == 'ap_supervisor')
    data = load(path, digest, BASE_PATH, base)
    seal, source, policy_bytes, allocated = data
    policy = ModuleType('zip_admission_policy')
    exec(compile(policy_bytes, str(path) + '!/policy.py', 'exec', dont_inherit=True), vars(policy))
    need(seal['diagnostic']['attempts'] == int(policy.DIAGNOSTIC_AUTHORIZED)
         and seal['diagnostic']['additionalBytes'] == policy.DIAGNOSTIC_GRANT * int(policy.DIAGNOSTIC_AUTHORIZED),
         'A9_EXACT_DIAGNOSTIC_GRANT')

    allocated += (HERE/'emulator-spec.json').stat().st_blocks * 512
    allocated += sum(p.stat().st_blocks * 512 for p in (Path(__file__), LOADER))
    need(probe or (raw is None and guardian_role is None) or policy.DIAGNOSTIC_AUTHORIZED is True,
         'A9_NO_ACTOR_WITHOUT_DIAGNOSTIC_AUTHORIZATION')
    with use_selected(path, source):
        if raw is not None:
            from aeris_runtime.runtime_zip import raw_actor
            return raw_actor(path, digest, *raw, probe=probe)
        if guardian_role is not None:
            from aeris_runtime.runtime_zip import guardian
            return guardian(path, digest, BASE_PATH, base, seal, source, Path(__file__),
                            allocated + policy.RESERVE + sum(row['artifactBytes'] for row in __import__('aeris_runtime.launch_namespace', fromlist=['retained_campaigns']).retained_campaigns()), guardian_role, probe=probe)
        from aeris_runtime.admission_supervisor import host_entry
        return host_entry(path, digest, BASE_PATH, base, data, allocated, policy, Path(__file__),
                          writer_authorization, on_received, requested_role)


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument('--candidate', type=Path, required=True)
    parser.add_argument('--sha256', required=True)
    parser.add_argument('--guardian-role', choices=FIRST)
    parser.add_argument('--probe', action='store_true')
    parser.add_argument('--raw-role', choices=('backend','ap_supervisor'))
    parser.add_argument('--raw-config', type=Path)
    parser.add_argument('--raw-config-sha')
    args = parser.parse_args()
    raw = (args.raw_role, args.raw_config, args.raw_config_sha)
    need(all(raw) or not any(raw), 'EXACT_RAW_ARGV')
    need(not(args.raw_role and args.guardian_role), 'ONE_COMPONENT')
    raw = raw if args.raw_role else None
    need(not args.probe or (args.guardian_role is not None or raw is not None), 'PROBE_REQUIRES_COMPONENT')
    result = run(args.candidate, args.sha256, guardian_role=args.guardian_role, probe=args.probe, raw=raw)
    if (args.guardian_role is not None or raw is not None) and not args.probe:
        return result
    print(json.dumps(result, indent=2, sort_keys=True))
    return 0 if args.probe or result['status'] == 'ADMISSION_SCREEN_PASSED' else 2


if __name__ == '__main__':
    raise SystemExit(main())
