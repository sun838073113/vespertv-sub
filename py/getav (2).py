# -*- coding: utf-8 -*-
"""GetAV TVBox / 影视仓 Python 源（2026-12-19 实测）
形态：Next.js 站，用户给 https://getav.co/zh。HTML 页面被 Cloudflare
Attention Required 拦（VM 境外 IP，非浏览器请求全 403，含 Googlebot UA），
但 /api/* 与 /_next/static/* 不拦——逆向 JS chunk 找到数据层：
  列表 GET /api/movies?category=<类>&sortBy=&limit=24&page=N&locale=zh
  搜索 GET /api/search?q=<词>&locale=zh&page=N&limit=24
  详情 GET /api/movies/<番号>?locale=zh
官方发布页 getav.info 列镜像 net(主)/me/live/co/ws，API 逐个实测
co/me/live/ws 通、net 全 403 剔除，主线程串行单镜像首选+短超时换镜像（2026-12-19 实机：并行竞速版
类型下钻/系列/番号仍转圈不出，疑 Chaquopy 子线程里 host fetch 失效/
不线程安全，线程竞速已弃）。女优/类型/片商/系列/番号列表另带静态
索引兜底（类型433/片商109/番号159 全量，系列/女优前300）零网络出，
下钻走串行网络。ext host 可钉。
分类对照网页导航（JS chunk 实测 2026-12-19）：主导航 首页/最新/热门/
搜索/媒体库，页脚视频组 最新更新/新片上市/无码/中文字幕/4K，检索组
女优/类型/片商/系列/番号，另有码页（sitemap）。源分类与网页一致：
最新更新/热门/新片上市/有码/无码/中文字幕/4K/女优/类型/片商/系列/
番号。女优等五类 folder 穿透：列表走 /api/stars|genres|studios|series|
codes，点开走 /api/<类>/<id> 的 movies 分页（实测通）；不支持 folder
的壳点开走 detailContent 选集兜底（首 24 部，集名番号，点集现取播放）。
源名带 1219 版本标记，截图可辨装的是哪一版，实机确认后可去掉。
2026-12-19 1219e：交付前壳模拟全矩阵深验（技能 references/
shell_sim_check.py）修出：签名全默认值宽容；女优/系列静态 300 非
24 整倍，第 13 页静态只有 12 张且翻 p14 跳过 12 个实体，改尾页
走网络满页、失败回静态尾页，静态截断类 total 不再造假 300；
tid 编码形态 genre%3A1 下钻 0 条、pg 浮点回第 1 页、详情空 ids
回空、localProxy 字符串参数 404，一并修；普通分类/搜索/folder
网络页/下钻 p2 全挂回诊断卡不空白；通道记忆（fetch 被 403 后
urllib 救援成功，下一入口直连优先，不再每入口付 4 次 403）；
status 均 None 的 fetch 形态兼容；类型/番号接口本身无图，
folder 卡无封面是站点现实，不逐卡补请求凑图。
2026-12-19 1219d：1219c 实机片商下钻诊断卡（studio:8f3c748d…=
Attackers）加载失败，remarks 截断看不到原因。境外实测五类真实 id
形态：女优/类型数字串、片商/系列 16 位十六进制、番号字母码，
/api/<类>/<id> 四镜像全 200 出 24 部，接口参数没错；但 API 拦
okhttp UA（403，移动 UA 200）——壳 fetch 若不认源给的 UA/头，
下钻就整类失败。修：_api 宿主 fetch 全镜像失败后 urllib 直连兜底
（移动 UA），诊断原因写 vod_name 全显、_last_err 记每镜像结果。
2026-12-19 1219c：1219b 实机类型/系列下钻暂无数据（列表静态出）。
根因判断：folder 卡缺 type_id，壳以 type_id 作 tid 下钻（MissAV 形态），
只给 vod_id 传错 tid。已补 type_id（静态+网络两处）；host fetch 返回
全形态兼容（content bytes/str/dict、status 属性、dict 响应、裸 str/bytes，
模拟复现旧版只认 .text）；下钻失败回诊断卡（错误原因+点卡重试）不空白。
2026-12-19 速度优化（用户实机可播可看但加载慢）：封面 weserv 缩
360 宽 webp（213KB->约31KB/张）、列表/详情 120 秒短缓存（首页与
最新同请求、详情->点播 45 秒内复用）。不手动设 Accept-Encoding
（okhttp 手动设了不自动解压，gzip 乱码整类空白），不设则自动
gzip+解压。双通道单镜 4 秒、总预算 18 秒，通道+镜像都记上次
成功者优先。境外实测单接口约 1 秒，缓存命中 0 秒；国内速度
以实机为准。
封面 localImg 相对路径拼 static.worldstatic.com。封面 CDN 拦 okhttp UA
及无 UA（壳图片加载器，2026-12-19 用户实机能播无图，localProxy 图版
实机仍无图），改走 images.weserv.nl 中转（ssl: 前缀，okhttp UA 实测
200 image/jpeg），普通 https 图 URL 壳兼容性最好。隐患：weserv 第三方
单点，国内可达未验证；ext {"pic":"direct"} 可切回直连+@头。
播放：详情 videoSources[]，type 形如 raw_1080p / uc-uc_720p / uc-ltx_1080p，
priority 高者优（uc-ltx=AI去码字幕版最高，uc=无码，raw=原版），
url 为 static.worldstatic.com .../index.txt?t=&e=（伪装后缀的 HLS 清单，
200 application/vnd.apple.mpegurl，AES-128，KEY 为 .woff、分片 .woff2
伪装且为相对路径）。点播回详情现取（签名 e 有时效），经 localProxy
重写清单绝对化分片/KEY 并带 #.m3u8 后缀防壳按后缀判型；无代理时直回
index.txt 并给 format=m3u8。实测清单 2260 分片、KEY 16 字节 200、
分片 206。vod_play_url 存 番号|type 指针。
ext 支持 {"host":..,"proxy":"https://反代/p?url=","cookie":"cf_clearance=..","ua":..}。
故障定位：列表空先查镜像池是否全被 CF 拦（HTML 403 不代表 API 拦）；
播放黑屏先查 localProxy 是否生效（分片相对路径+woff2 后缀）；
封面不出查 static.worldstatic.com 国内可达。
免翻：境外 API/封面/清单/分片全通不等于国内免翻。旁证：阿里 DNS
getav.co 与 static.worldstatic.com 解析干净（CF IP），GreatFire
2026-12-05 测 getav.co/zh/videos 页国内未被墙。最终以用户关梯实机为准。
九路：①官方镜像池已用 ②IP直连+SNI 救不了 SNI 拦截 ③公开中转未测
（API 本身不拦，先看实机）④自备反代 ext 入口有 ⑤cf_clearance ext
入口有 ⑥同库顶替 Jable/MissAV ⑦静态索引不值 ⑧播放/封面 CDN
static.worldstatic.com DNS 干净 ⑨CF优选IP 换不了 SNI。
"""
import base64
import json
import re
import time
import zlib
from urllib.parse import quote, unquote, urljoin

try:
    from base.spider import Spider as BaseSpider
except Exception:
    class BaseSpider(object):
        def fetch(self, url, headers=None, timeout=20, data=None):
            raise RuntimeError("no host fetch")
        def log(self, msg):
            pass
        def getProxyUrl(self):
            return ""

HOST = "https://getav.co"
CANDIDATES = ["https://getav.co", "https://getav.me", "https://getav.live",
              "https://getav.ws"]  # net 实测 API 全 403，剔除免拖预算
STATIC = "https://static.worldstatic.com"
UA = ("Mozilla/5.0 (Linux; Android 13; Pixel 7) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36")
CLASSES = [
    {"type_id": "latest", "type_name": "最新更新"},
    {"type_id": "hot", "type_name": "热门"},
    {"type_id": "new-releases", "type_name": "新片上市"},
    {"type_id": "censored", "type_name": "有码"},
    {"type_id": "uncensored", "type_name": "无码"},
    {"type_id": "subtitle", "type_name": "中文字幕"},
    {"type_id": "4k", "type_name": "4K"},
    {"type_id": "stars", "type_name": "女优"},
    {"type_id": "genres", "type_name": "类型"},
    {"type_id": "studios", "type_name": "片商"},
    {"type_id": "series", "type_name": "系列"},
    {"type_id": "codes", "type_name": "番号"},
]
# folder 类：tid -> (列表接口, 列表键, 单体前缀)
FOLDERS = {
    "stars": ("/api/stars", "stars", "star"),
    "genres": ("/api/genres", "genres", "genre"),
    "studios": ("/api/studios", "studios", "studio"),
    "series": ("/api/series", "series", "series"),
    "codes": ("/api/codes", "codes", "code"),
}
ENTITY = {v[2]: v[0] for v in FOLDERS.values()}
BUDGET = 18.0  # 主线程串行双通道总预算，单镜 4 秒换下一个镜像/通道

# 五类 folder 列表静态索引（2026-12-19 抓取快照）：零网络出列表，
# 防壳内请求层抖动整类转圈。类型/片商/番号全量，系列/女优前 300。
_STATIC_B85 = (
    "c-oY`S#ummmM-{LIC{BeV?tGgd#v*Y?i)xJK~g1MYfFo@uBNM`Hc54_^~?)E5c^6BBme^30fHMg5+ruQtnNQiWkhB^=`YN8j%RuV"
    "iDZp+H5x%>B0b%YpXED?AOC;9`b+Y|Psz_;{a^q6zkg+Z_4QZT){E-SyRW_$hVO~5zxwLmzQ*g8NAC>uXY04{j<h_x`Hr;tBX6^p"
    "_p|4N*%CfzO4n(<Ei8I_aJPQ&;;XNH$FW+k+XmjK%^hTmFI#VW(sx_m=ehLuz#|^e6Vlgj;Pv|GO#a}>S6@4>>os4uB)vZV1aqLj"
    "xAgb$yeFSkcNg*Z(lA@E3m<RfTd%7-8?}W;+3G{QZTpU%9(`<hIq&QL>TBC`Tk{e$t@_ADZD#YUuPx7M{XKmPh{oSyo1!%<npC!U"
    "|H@ZiyN1ysiAh9myq?VuRzWLAk0BlU>!o+q?UCxiIL0wty=p;kEl=U+tFNUg^tRAPFitkLgTMEk*53<B6Urx+vZ+06m**SJHyne$"
    "JRh3G+OPn_XuTm#wH=M81DHbIgLj4LYAVwAH+t@8OWQP@)mn;8L~J}=V6L!Cvo)Ha&8;6ktUp_<KV87a>+cbgXj0pJT;1KR9xP<P"
    "_7V;Jf-U&%j}wXmZ9SrC6XmUJeKMc<P~BT%BB_sq9(vur+J}7T5U(4WeT6i5Czi8~-ug{&j#;ch*i5VUz4^ur-mpAPD;i9HK>97#"
    "ahY>^N9+BEwYhsl#nw;`6L)RAy89M8u9?}klvLFRdq}GEY+cE--C(XUJx8`?WGY6;@6Ki0LwF0EpclfEdcK1ndc$mSnrYAqu>@Mk"
    "`@VYL7|*#y0H$6x^dVmWW0|fV&!w-bZtvBXZ`PLw>dSYC0!C|4$7`}3e;NL#wSl4lD9scwg{cL{GSmk0VohNef=Gka-hOQK4A=Jd"
    "vng5_-fsyIZ^G6_c5j#_s6S@<OpK|a#{2+%z}8aa^Y=Wg_v|rIHHFlqCmw-4^68!0KIUgzTCXr2dOu`+ll9?U@F0y@tXDMI=fhj3"
    "gPsIwgWB$^?BH%~82ZKZwH~oZ0&8#HRJVIDT5Wk<lhHQxep>Xc)&1UV2ya+YD@UuTgX(K5G^kmKucfC6M$$wQj;lBcoZOh*tdC9L"
    "V}{;j-_<Lx_fBUcFIX3~*1!t#Lq7|a)S3bxXZlWLtFNH}wII5zXFn*7CiV83J}btT1Ngz8Yd-R%G7t49&xr55*6^(5^Wjm&;*OzL"
    "XbbfQR!^iBEqW^c#`3nGWLum6?Aya?^T)(~hSmiR^H>fgz@u7HZ-%8cXf_E=WoZS<<_lbzt?o4Do)TmFt=(Z2_WWM{=1FyTwKh)*"
    "uCy*zWXpHz!*BE9)qH=NR-xs9l~q1En?HC&Oe+g1b(<=F>^AnG;7u08{QV}A$<=$q+8Tde-G226QJM9h|Ei3tt=Yh(J;=9T=I<aY"
    "uGLzI%d4NdRa+jf_l{M!?-OqqDv-5MZE?T4_X=8+Es0mig%nLT=wHHqYaM7hys`aIx%VLOwc(ddf!9jRVTM?|Rh!--!&|T_y<Y$L"
    "jCF@+IePDC?qkFG?UyhMmLA15v`WFB`>kR8rcET(z4E*^&2%nwfC3*&@6;P+!Cth~iI-VF&#5r#EN>%=*)w7~!!otrmY+#+e*0E-"
    "umS4Ynv-cJUA)R-hXiZ<+M|{FvpKx32UO+;jCk;jVS@g1N3F6&M@!QMv!S={t!FQ0|FM<rY}OC<vgdo*$`nmPD<ak;`OM>dZJu{m"
    "(~psW(yqiSzNcBy{)~g`J^h4)T7S?Yd~Ilh0F_o33b;)@#F+F=z9uc3zxvJj#>@+dC;q`w=!$}6+~%H5jR8ksXx^IE5|rS--^^B("
    "?6x+V)%okuZ2Vmdtx2gT<FoiK>^JTLOjrf{VMElK0_>AEcl?3+dLK+EbE}4Zyj+M{ed|%<A!b(S0h2ckfUo)yo8}n>6t&n!-mf0a"
    "F(__P!l#wgho+&4iJ)4T86u9aVUOu$y}>NaAV{{f`H973q}$z9<`dp!@O%FFN&fC#{aHU*jn;fD=K0>O+N&kTe688g%Z&$j@~8c^"
    "*E@}uZ$LmzD3_-?_$u#TuYc^%MqV-q&<LIuc=E<cAXP|4?Iv4bM=K8I%*NhrNCwy^yFCjk6o6Rq-EejLL4NB|ef{Y_wxE5%8-%|K"
    "h{YO<->)sL5U^`eUBSWm+qLJtq$vx8A@z*OEa}%Bh8N4T)t%>rP+P;;%0fS{?%yZ(q(CD|h2F~h-sLl}rMA``%pnA_p7msF!2ej4"
    ")N;mJFMs!he%^0>0`XXdSGO10%=EB6u=F$}TXY4Wvnl9)M*}p$;36N|$`&E`exbt{?d8262+k5H7h0$VV>+-m`CU!d%hLPeGv%hY"
    "NXD8TfDl@o=#yP+IEohqvq3&SP}?K3q_vf)wCv<ewsM#4n3f2ykmRN>A+?MNc1r4f_lOb%qzV=VqGI~BSXb*=HRruKMInIB>ONs^"
    "sTqaUK(_O)-nUH-kT$eUM4a6^BuLP|$1BrbjbN*iy%>aHtM9(fA54*!C{!!&CS-}huTgk4Jk9zhe86`!?8jBMK33s$c(#(+#;g1J"
    "@H%;dS`#amY@?^q_o6nulMT$VTdcp5-@P-2uf)jJ?PdOMOE1V|KQ>$azzRx~)Gjmf%U!n5Lc2|-ay$>Wst1p2@Ak5x8B$%v2DX6D"
    "{;aYA_|m**516^OHb}J4ZUW=%#^40F5P#EHcnjwn+RoEk$EGlU@dS&)>xIwCa<{o$BLTCt(o{$c2zLBQ?d4(Z0WiN`C=RxE<4<A7"
    "2#M;YuroP(m@U7cz1Q5vesOK_V>bUZ-`oRy#RO}6leMV<GJ)D*Vek3X?dr}fd&#DDvm}2Xd|2j2t)bX~fXM_))ecDU6>yAwh<tsM"
    "a47AM&>|t&o@Q$*o?zOVmxR=+x#fRa1<+U9J~>OwO=ebT=UymhZ~FoK;eYn@)(;2k0}t3Y_6l)hgf=!&A0~)i`0PB*mb)UQ<_RV~"
    "SX1FcPwz47WF-x?`xLGzw$WfK(f6XdJxUxuHCEjv^IWI`2D}QN<<IUAlNlN)7)tX&=P3P0=1qTRGZN5v@KkM1Sv#B3Z2|MW{LTt3"
    "LI*vJmd{M0XBN7O4M4WD2hIH{AoVn>)8=btW3H+l?qUA{6o~(4C$otq!dQ9>m~~dB8*la@Lo`9HY1ydO-p=Ir$vFFkb>i3AT?NWx"
    "VbWygkO{HQ*kC?+hk>(g75ae*(tju0ohj3agFN+*8;w^tNnx~T>#9G7`65i!J6&HN!8d7cR8HE>x7bv6sx{SBoMnoAy@K9e6BcJ<"
    "dkPsl1!7_Vd3O#hjA?09&N$X|+J#qa4Q!NGIyHoMbm&G;(c|?#*kr_NYI$|o&SKEU%x2cRkgq%~@3Jz_{nMChqi=#EL9Hb)50CA^"
    "TO*3BjpV~Ugil*<TUs45^cIDBVOvmNeXBwz1rPFw`3$_KTMS6`*3-o06$qtug+xJXLN?fBsTlN>WkN?CO@(GZJkR%T=O5nwV+-0h"
    "e@n4A9a3OVU}XyKb>rz!c`F>d&<G{<=&+BV_LLoqMdB09{z@<19mqzW)Rzv~z81!VWl4RMVVbGYhr{qNAO4m2^&z}WyI={1VAX?P"
    ">o?yj3t6ZOPhtJBI%C4ZD`Q19w1pqqO|2ZQCdKN92Mml%t%OY$Fy-D*_(5}xrNgrvS<#$fS_*ZK!>mwT;n`xDM#`y~U(H{<f=JXp"
    "KBU;P1_P~FU(?Gq3!GrE9-1V-L>Y+!3b3H}Vx^Bsk~APu*kPu>{$vb)UIfO3)<Px5D5)bAXd3Tp4Bjs0QD8wO&u?lAkBKE*?FF-+"
    "GqzOSecv*tc41u1Cg2-hB^p2L#}cyV_ZZT&^a%6L`}z98^Oi_yN#rTl->+x=*h{Oh2nypcg3Ru1!5WsNS}LdIF1~7%18|OxY_m$r"
    "H)ryX6o@avNo<2}FI4vrh>lwI+9li3!?vT?O|~5^0VzBS70u}#Y|Or6N4_MPPBX^Xe@F;IqaYT>xjPMlx2ATjMJt{P>jRSgzCT9f"
    ">*>uO98#24f0}lTHm2AQ$<Zjn@<Xrd2XC^6qj1d?xF5Sm{=QZNG@-_`iRvNYGMyS>&k3Ljn3N+vPJyzRPAb8G-zvCScoEFOBQKz3"
    "DSn|p#A<!DA4J4&1?~&*!+Q4q3>L49TVWX;CHk#UwpJ!WB~zYlL-@1#O;)6K5&dS5yzgdXU^shzGk>>4nxRE4DVhRMn;0!gt;6t$"
    "(9gje06&5l6a@K|$)$x&1>6_Lp~KibY1k~30+}3XVIxbkn{v({@8|bsfSNh%sTF1u{I<5#F6i$n&lO~0nwXkeENIoe(c0d4cCev>"
    "x*F)1tpN)W(~>WhZRLPiY37n=u3$j6f0KQG%~~#Rc6E2G_HvV4smVKK&7&f%yRSi}{MKZBZGf<!R&;ExHx3}spen~`tily#nhec?"
    "CQwg|0nEZ<FjPG7`4D~p1M`K^Y;v@uPuQC0tE1WBcx`$QxUIywrc#u{<Jsgod43=JOT;rdhN8l2tq_YW90kTCOt(FDefAhaYZj5p"
    "spY*=#z1RD70uatS08#vUYO2IDT;4!^tDg|3Og*`VmZ)S&Sd7&o>wc@TI5NTzg^oq%(f2*Sv-A>f8!sQu3ath0Mw$T18V=+D)~~{"
    "$#sPHS?Hs*<&wc6so{bC*2WbJRjL>ZogXa?XtK8HJO`P`ho)KxO9N%4#iqvd_k_C&#$)Qd=)(_mg$@!aoWPsk+WEp2QAlW}{*-*4"
    "LL0EIA8jTv^%pQqsV_eVa-fh>0VHKP$49=JQgqFfpWbhVNbn}}yF+DVErklC41-nvn9a{qbg4-wEu|a>s|^h(x4hUILm5J_Pb>CU"
    "q|}sN+HBnaKyGc3<>1W%24!w(QAw$*-VgcIL%6)vJ<1vuF<hqX-RJme%u*scTX|Wwjdn9QfXy#`%;F$({X>6kcbRm^=tg6nd@xOA"
    "1{%w^;o6i<h4SwY)}RH*Z7kMWq^bY0)fj|8e!|TvqO;u(C%F|iEh0{wo61LKYtP6#@C(~x=p1?txNEO$dt3#0SUEF>w1jr`i_9(g"
    "lv+G_=6B{;gOrqnuQM*KaDRchby$CBhGc|8ikjhgQ)*+c>pkyyw`8%}RvwPB^?E(5K(kl(>*H$$ou$eTav<d&TPHe;cT9EzfvuEc"
    "&>N$0(8%4|i^H;(RH3KG@3YxW82@|C7@dxt8ZA4xw8AMTjT|K#R|W62D^-L#990(4=>4_zrrtJQzal7wXdXOe^iw2Xl~bCJJO!A8"
    "6{1A?{$};#Gt##F59l=YZcDA{rQ1#O44n<MU;0kYkL9xy`Rt?mt?iON6^sC@yZ7_Wx7rsfJ}5aZl=Z&=iYTKIC5Dqti^slkA^Oc+"
    "2Pb=5TwC}sj;~{VB|Qg8@N{B1pI9#Rfn<E6>M3e_4;oKC6z>TY&6>DV{a7AMs&wW2LAH3WemKuERYZ806w@DTRGy*d%(fPPsN%4k"
    "6w#k>o4FTwez1!9ySpW}GMyHLoLa-4mXsU2m#qMt7AL_lG~eFNhbC(ak0={8JXB^Yejl!1zB$UUMXyOgh2E*W=U(wGFyw|ZMES&6"
    "%MmHKmm#)_bF<Rc#zv`*sp;Cxozg-T3d?%8@=-Fbtt3RT6U_3=gC#vAotCs8j&oE@r#__Hs&p8d<(yohuUWAvn57ec+M7^G=;1!j"
    "f)x=LwGY$pfrQH5dci^NXHn9Y=xMjjVo(8ak}Z9}Px-@sQ5wbUR~SOYWBi5x*s6bcm+jtdX}prPv{gQxKU>6YnVuVWtNZtL2t;S#"
    "h4SWgps?@{*u<!64sdX`G*eRVQW0n6F2k-OQ_6rnpIWJ}zACY`EaeS#P_1~=)y7A~7>jrOa<r}d4#U4z>`j-<uzAx9WkXunBQ_PP"
    "x{0`|S=>^hovRXa^$*WlNnLGinMl>c)lcSUIZce2?QE(HNm>0%&bR3_h_>58d#+IQy-UC{#iv}>=AAb*jkNQs3gbpz07J8|zAPz6"
    "70jR6%r}NhTVbdy@Y;B7bf)yjDl@sg0z(6-YRqnCb1yzs`(6>&WpAc<hjq-ogZkW5@v>CKP#i&N#l8z|s$}K$9Hm@aS$}QlIY_*}"
    "*SPbtY_oJ!v6a_t<%EiFWRIhnohkND*+^CvN_Q0BCH#VXCCq55;4de^o9v=@f~}vTQ^7=%cO1X7-RC78>#LCUa5mnXz3nZb17@k("
    "BiQWQB`%fC$>jU5%M9b{DxLb~GY;Gq!A7%*zjoI?p{~?P_iSwko^XjbIaW~Xo3AfCDRV6A$i>(2nqUt<`Gm9-B<rajylWLgIfeGI"
    "KP%8E$mlZvsZ@PQ<_$LK012c!<|$i}?Yu30o$Kg|0F8I_h&;`q-Nu7EwcQ;S5wlpeVvs>Nz{N)_W(vUC#;dXHa5BF+U6$TvUN~Ew"
    ")e+?)5hYYQr#?5)s(8?`Q?-9=?R6!kPM+J!;mG>8f8QVKya6jvo9g?0za)c_HzA+ft@j;p@@KcY{cCOdMeX&yY-6&%JkWSr;tR<+"
    "UvhzNZ&Ms)Wv0BH$_>4*Dl)VPapd8_)B4)of-fv#XaeOuuj*?LOP^qtKLshxAFP!rBous5<r!KVk!YXz@#p{eYw({i0*$5h62aYO"
    ")hVf?kBiDD(BDGCo%#G*B!A?_)iTeqDD=O9|6URsyAY6;vMaO(du6Ye8f>cy{`7QcjNSbbyD(L6Z73XGY`dY$4JcYzwn!Fh5*_xh"
    "uRPDz9+fpsQ{}Dadrz{DtM$HnWi82O#__ZL$<jI*p6Td`-c(OlSp6}7JH<5sr5SQ);CXL;kMsxr@u@miiJ@%j7QRUrVij+e3aS=f"
    "WkUnCjn;?%?dz|8{^jrS_dlvyY{v)<&k2QyT*nPKanx-dyL9;v=CST;-(EaLp&&{D|MC031%F9?{$upx|4e@RWA~-Y-5s`RR74b5"
    "PHYKRhQS~H@BjEq(_96PZCIuiCZUKU+JUYh{_%$&0xB(_oWQ4}UA=s&!}et*6_`Wnr9qm+dN9urhJ`_Vu$*lNM6<5Tmrs8C9XM4G"
    "$ozDyu1jaSI}G2hxR!J<k_|u>>A^xjF=ZM^8475bkVt$kPJ$~xM*p7tLI9bPb)OD+?&Osd9fm0?X%Ko|C{k%hp&rmq9m9_jS4O^L"
    "%7|vyefi|E6F()vF9}6KsqFJJ+Fk3sdac88{YsQXk!QOi2}D7>(Dh@HnnsugewvyQRm}uH{~w&Ew?7~2B)+V}w9QH!#BN~uMq;`p"
    "(xozTEiVQ|C8kGg-TBKe0oMA{&lF8_ozKVn_WJn_!;=*dDE7e;R_IDSoNpyzh<U*^g!}BJ818iE#Z#9qbB*nhT|IrNyF++x#R9>-"
    "I5B)Du=QAp9a*7m%EU`O%o>dG)s>%;zkUDrzfrFG$h@vxJ$16fH|$Ch2}3y2jS|x=_|1+YL%Io8>qVZMsKI{z<@>)R6fE$L>}lum"
    "(;XJL*G+_xT4o?4%hjU+_?o^Kg&t<?s1*IR&aPAEE}SBd%Q&*muG8P1>=44MIBsmZf#b_C6vf=!#I}4mT(<8RA|wVm*?IQjxz1+U"
    ">}UIV@nkmy%XceAkXnvuduizTdN44XOd{LylZ1*cS!*vqds1PqCyp%hY}cg@Uy4d7B42>rMG~jQSfG6fC&zSb3t~kY>feL^6@33a"
    "c`8RX;6&#)$2$z$sl<*S8MYaV*eggTLc@shYTyM?>~pU3^!L9+{{wsJ9O3^<=ejz<WNsx%A#Rps#nQG4_BU-Ow8Ic9jT}3SNlo89"
    "%r_oEyXTL|2{0+o{n?P+r$II8Rva<~SeWB_g+#f&83|#Uk>l8bs^<G9_~HLKb~=cD`SGX!<aFr~+I`d6+1cSj>@7PsVk>cyKo;!l"
    "L{g-_DeS;89NP`as&*WQR^nQdBinlF_%~-eAc7Uwup{B6DV|<IJu@~#&kblN{E+49>g5v`PF*ABJ-QWFPh30M;ktIkO9J1t{n(3*"
    "LKZwHmM-WDWe|m`+U4?<E1l=KVEV{jT)A@PREOn=iW#^OnB5n#T`0FuLi2(+i6>&Lm>sD8;rjTq>fT;9@`P%m+|NfmbK@)o)vefu"
    "2rM&6A>+kP_@<YH;9x1O&~h16-Z*vXdUtyTa^uvA4i{ztO5BViFOhaq%*`@WH+Jzl^raCq#OwNRKOejCeVqJw?95L;{{27bILuLD"
    "z0nQgnSLdKq<W4pq#+9CvlGkkp{Y_!#-1IK=%4-j55FWoak<}-!OmX4bnOJB)vP2zVtAHeI#JmShAGr?AS@&FVT8yeUrmC)9{c9U"
    "pZ@)4vR+4sclBb|71$c+Ov5x1I~6{pRF4-2ekh$N2|Z~gA|{>L`Pc8G<k<PnE1j1pMSp~gPu}P}-{Csol`x7!1FFq-3NB6q*i_R9"
    "V#t(-hYnuTajC~QsjB4&$DBA1i(?BH<`CQwnSlcvRWcEwV@B|d9m9eUlJUx(OlRXy^3maZ_A#F{aI7Qi?!0*NQimh$ib-HXCRUQV"
    "1xx#GYKt)ROeYc02qbLzgLMk_H%F954cVnLm?j*sN(kK>Ve{g+WVJ0J{nT(|AY&^HeOh?;H|MUMI183`kAj_VIw&1b2`wjtnH4b5"
    "1<S+{5Qay})rO34$ob;+OP$xwo#-a8V|_l@#p@TZL*mSeZ^qENwhv5RSZp`)9GEzfS{6`1NYdMV?&5`uoyRXX%RE1u8s6*>hF39w"
    ";Y|P$NPl6lLnpOhDh$FHSOGKO<;xe&oucaUBTDq@g>w)$vtoNLtQ9B*pSs{>&o^D5=ERR&!{B)A>A(MQ;`?9z^N*#%S1!f)3<aD&"
    "cd5g4t%`txkuXD17#18Dxv?ibKXM?*7}iqdxV2k_za@`Cyh~?KLhOWNRO~PTWJ_e=IK@;0;0)}P1GDZM(EP;J_XjzjD~}?JtCwND"
    "rR7(Q2>ToO(z8nj7h9ABo@obZ;D{g~BzyAIsVo1D_SUkFN?TV~2Ry?{Aj1gOEe-&>3gu$Oi50>l2@~Ho;)IdFB{CVlcVsj8oemFN"
    "=foatd*HaCQ;Y?~VnZ83SxY-mNrekt$FBVJWBm6hp#loOy=sw8#fHs=L^)VZK{IG+Gjt7r1pp2hA=-zzsqABa{@}JM9{h~&ZrlKd"
    "HGCKjJMs({NC_}b4`&7`RH&O`b_Vn;kqrp0``WoPr;gztUFWWM@p+shyFu@C(8<n<@DdZt2QrIG*f>aI!$>?Y27y&I&ELNN>tDbB"
    "@dwKL93AZf*6g|j3w#%B8^_Ww1_LCGVL1Z>PZ(0p*G$aUZa<>5@DciTcV2?S1N;NIgg&x8&o)bJY}>Kr#ztgVFf1G>n|)N9>bvsS"
    "zyC~C5=Zq@=ZR|ojS@b9kf|+wSe!y|tt0`E60q&A?^zBZg6^{*-i33`nuO2hb_Svg16nbl<j9+gAyS1-ae=U4G(0PX?-H|fy|Gc<"
    "o~XUtEeo$~v(1;Uc6K;6^s)^T0e2;c<3d^4kd{CI$^ctguz)Iaq6%`_84X)h{4j-F_|UmVF^++G`Mx8hgn|*0n6Inz>cz{)x=x)W"
    "oNOJ%dtKcZ!OXIfcnRFD#4!A@JTC~b84{>9l9VGukn+xpswAwP_<MH6NnFc>^JE5A35<%=vmNQUW&+}=Lr5*sQ3BQa0>QkBZTk_3"
    "9=U;0>_ierX##PHfH6WRke}Jx-}i?=KMo-s)uT*8!xa@Unh9$IlqU)Z33q^yfdg%cDXS8tnWcPfx-mFGApD5Iy>a<U2i&+y>d81v"
    "Tp<%_mc-Y$QYVG7Pm<UV6IJe&ecZx;Dr@;U{JsKL&-W@KCZJ{kEBl49O)X&riEmn|9RmMxG~lN{{O$Ybe|-Pb-#NJYxemB+wF6Fn"
    "#kGwziG_fVP>hzqs1wsUmIy)_b7=3;{cL3_zuVuqzW@oYFCD7iW#&GD-M&2!_tY>%1$G-I1Sr8TyQgvD0}Dq`V$%0iB^c+V^Mx1L"
    "?yu^1N4CFFySdY$@*<xxLf858Kn+$U@xedv2ooc53Xu#VPz3l@1TJAjRXa}U^`ZIv)}*Sd`iv^qub#Vr{|99(z(XT--4Jf7UE(ev"
    "{>YcM=a>)++ijlInO({T#xZWA=P~ESj!yM598!=14q51v!w(lCEKFbkxNZgH891(QbK3aQsXt#kbM^A|D}+hfDM|^&7FaRd1}ipz"
    "sf&e&Da=^l+m;u@kxe*+HC)?x_m8do-dgrx0!)^zPpcIFr{kVK*VXl{0>`f51-2apo>#cDaMmFbaCj0BRDtb$ZWXXITOLq_6Q5!C"
    "%U3UB(I&+JfFj_EMp2<cL;w<6ATLa%5iky8mDJQoN7Z@P88w<8S}E)nFpecl)-_FS&k{-ML{4NyY-!eD9<o<=sBZ1WMs;UO<uX6h"
    "PRAkhmQ{%@BLcdQV^K1)5=s}yA#f52+o951bSR*=w%4CMdtE)GQ5$_PI8*WIxR+0#0`o(!r{r;3RuqIr;mwnW3Y!$bf3s36B&_%E"
    "-~SZ+HakF%Hmg^|Szg6)0z)JsNy=aVx;_;Kd|b~86L>FtX6VIiw)&8Q^>je*3j<2O;<>3|0NdJ0Qufju%QI5AXkf@F@=C{^zcdo$"
    "(2<4&1hv9cl)$@@$ixc*+k?eTy=F*zd$zhyKY6bTJ%0wxE?ptb0ph_!GXtm!$18Lvw#pSi@U9<uFv%Rmz4at}`1H%$U;^X0o{Y@Y"
    "iA8CDg_X((5E3IfO<#(Od25fSYcD@=sk&*li}?^E2A&m%5(X_w3%w%%LEXR%BB<2Fwb|jD-plqz+Dz_D_w}v|7|N-HQ5rjT7zL&*"
    "HbKBm4(!k{fmDRYwWKF6pWx)jXXLtkqDu`Eh9G_nAFjk4U>DO*gf9V}KvSC0*`I$T-}Z=Yy+YJ71x&RE6yiwNl14F*7e`4Dz|*#Y"
    "F>KD59ZydGlq79-kVk@xT1h3eniIj-mSHJKVI`hz1B?hW3<YE1dxQANR)@dLVP*wP9>U##&lMCL7A3auU3jmFjHHp$V4bJVoFaGq"
    "sB3tc_{yqyflLC^3}NPrS-Auo0yuFN#Zd#51ARe8e&G%I*H8Pi$+c{JGMgH!?cK_zhRW9O$fk6k=sL|j>;zDyet;ba3SH{iFo*D;"
    "01M(kl>}b8a=y(lO~H37P!=YfY>=`P48UHyi35FLc)}NUpt2^}!E;rd@##<(&URnm8Ho_^KX9OVWWl&z6hh7tH?`aVxP<Uc*U7HV"
    "HdFfUYI7JM;Ut0~046VmcEQWAl1`We!idSNpZ@EQ{|g`cS5V>fwR1q51_h$v?MHBo;o21T(Tac%V<1OgQjZZG6+d?7;^pInI*-UG"
    "y>XGHRHpEyZPT@dk(SIw659z7vgsQJ*3AjZk9q&yY;n0f(WCz7<uhlPgA5a{HtbDemEzi77(}L<$ka;UIx5?{wb_{8%IEig-|xlG"
    "C$9XFNq1g7#dCJB)uiDavjlA;_>(YDGB8uqjUtZGEWFD1p0pWBi65qEJJ6Pn4|>L>XeeM^0BGdL(AUkAVq8$tjB<(g!%4RS#)$F%"
    "(0r*;GG?J`1IGd1x>3vpKPP|u%in@F106qi?K-b8rFb!Pfa8~<Z-6l-fCp@dYrB$t+RLX;pF45t*oEJE=DORg^W@dbSI#oVv~4UG"
    "j%X@_5-NbqMXn1C1fXph<mA;xA<K_j)sN;E>;;@|$Bd)|!ooBQ4Pm5#Cq2;4^5E@;y3jD&zL_oTHoM{MkJN^D{-nwzKhp_Uubrd_"
    "0jw_6o&yKlOrv7>6xz#3eHX?+*s7jf4cVC8%!jt}_r0pd>}ZIp>nan$l%^L!H1Y3}{`W(uj6`@bIg(+>fN%_>cHYnc=J)-{5@R|?"
    "0q2biylwEJ!3L@0hC!h>ojCGM$8!P~e!i=kTC9w5y}=h46JC)A`)EfprZ{jZ8t%BntPz}R;ijsm&1g10LiNZ!z4f_?V}CrBEv(av"
    "tt#1eIWd+Y3CIEX0%YTt489@4D1uZNi5qg&8iU?r-6uLPoouT~nxL382@Hl~x>o9&rObz$V83Jp02X6pZalNSP~Ck)JusNXj_8nU"
    "7cMX)NnI&~Ex`tHX}4q;L(ruuq6kg~m#jSL%NAcX`X*E`7CgYEgh$3bdx^LULT{$N2vU(k!xj2n#tFRk2rdzf2Cz3Lkbe64mt)<("
    "1V6PI?eyi-=a{LY2tr_+zVEoD3?69^7m^QM@5UU>%BDXy-t4!*0_Tr^$GY9Ju-n-8z>7+5U=Ufh1Nh}*XH*=Ensc<m<43lm>++TF"
    "csD|*SRZ)b4L-?31z`jdVu5ZPa=_`rxno!U8vO9X_dooljp#7^$K0a82V(#Pdx<Dzjiim~C9wgqa@0wg?dRG2!)*1#zf|O%*Un*B"
    ";3#OH$g%Cv6=_M$nQmZE@ho5>d8o=m%VsCygiJ;6%dUU#ICt)oxX}@3=-LIf)sZdWsfrZBSBMc-o<JXavE>5pGEMV0%k|ME_-gHJ"
    "8f7p{)2@WE5mE*ocD*Dr7{^RKIIpP@d3-!Z8T7WY2mPsb$8<dbX#+q=OR_?Abb`cyvk?m=E5q>b8+RVn?%!(kkJl#`+U+?78L?U^"
    "D~1P0%9l_>C6^b9KZzU<-T+u4<wBM2+U~M0aX+fgjvr^%hJ);Yt>NOOaVgRmItFG6k1~}BM+Wn|>)Faoes8Bf^r+4J&cZiUj&2Bd"
    "jzR>$m4y-VNOn@+7x1SXheYMvrE8~796R?z)MhZMU4RenRHQFVILINiYg3B<?dz|iALC|+zw_6xlJ=tCMVp=O%a=}ZeFQx`eU{<$"
    "3327h4cfWpKdj<}eAl^?og{SpD7wE;`3a5056fx2eD2DhY5w%v*T*2wUHR@iew7}sF2dz13>rf{9erx<WM_9bhvw<w>C<=J-RJl#"
    "`Qhs$W0y~#KgCFZ9#Z%5Ie-06yng)l^{FK)Vo;IrlXTXrHALshOXL;MZ%=ms!HRFFh2NlAdwLd^&haeh;p@e4*#J#iJ&S%^=dWMn"
    "d0Z@0gaT|l_60tSWS1z?-K0o&Gby1qs9TNRd=@l0(fJK6NIg8=zToQRQyg-|Z!R(67vYzZZ%4m9eKPm__0y+#e)MqkLHVvz-_p41"
    ";p>JqFrG9E`YrUHcb)6Hz>A@W&{I2e<1E#n(QjWLT&3C|`dfbJBcN0~KpqZ1EPW)23IM25fFF)NKh=5sH0>7sE?Rg{N}iU?kD{p!"
    "rTwWgfFDvH<LmD1VmaW4&?iVqFVoQcaP;0%#+oM04@aMkq{<)KaekQkKqZBVX-oKF>mz<$=Q@=f(W4;9)l-Bjnh(b+Xxe#P{q=E5"
    "u4<|KhV!JvGkQ-*J#$|ldbqmH2Bhbt5~7o3P69ihQe1tCUT)2f(!aEFemGiQD2GcM!w;!BiE0)|jQC;cvp`gaLu2zp=!2V-Z{?gU"
    "JuJ;1oVq85R8L2%77Tk*jZQPye@`K9W)gZ7J52f4W{$SpSD^F6S)z)16sIMxQvOE$wsk|1^Vh#+5%{(&(A_7QQ0n10T2-DuM}$(3"
    ";@mrQo6>MJgr%8}siz(#S|9(0`S%;jh7=OZv{MhMRbkh;t4vaU6y2C^oI1gU8z(-Y#3iL4`B5x{s^@5K{1C+mm;S73KmJVLr)dxT"
    "O|<8SsZS77zL)s1`7GG!`c)zl|2Ac@z$?7KD>RMPi$GGezT->^TTA$*?^wd=QM`Qi68$azE~rUXo=CwD*Dh3Pr=n2jCz^_?rIcbk"
    "UTVuh>0y=?dRV$C8MKDd9c6wyfBlkT3wjitVVVi!B5~ZJ^S9TD;rO@Sr^||*>Y<0=)Gh6ldTL^JlXI<p7kzhCruHkHuq`;_JGJib"
    "PL}&TQfU`$6hAaIC@IEvpB|33k(2_ZKjw!JWyw6=l+5FFgjw6ZvlmWsBJ={APi?l&uvDo>abTN1-q{?cvn&9VJEX7WhgEFkX|*7F"
    "NKLHse<HH-Z++5;>|@hRmi2V^N#0%c@Jg(EqRF}^$}O0#oMA0PzcuGlik>)uADYyZN#e64^w1|`DSbs7&JS%WnmHm`i2kQOqR)9A"
    "Ri8>v4OPg6Y`L1$KcXc^H!iav@uM}F@3_RR`Os^*dZmkT4LwR`>#Q<cXN!{ZD_5?vZoOKJ*md$OgAsnTcz{Ce#O3^uC0ceiX~~S#"
    "GW8UwCS$Ljnr>Ir<~5%!6-wb~6|3$lhQ7#fl7DL>eWHsDy?PX?q3aCm26|`)ywb$A>e>3D@2=9M__v-Z#r<fe>RC+b%o&~%Jv4yn"
    "WaXwFX35-~XxbZMCyh$zh3m~Xu9uD^!<(n_Rr;+Niv1u4QvB2ylA={K4fSk&B?ZMOmd+1thpwHYb*P7)+*Jla>Y<_0g-aKRw(3!="
    "ql-m|AFT;cMvjQf4^vC)naeD#XG$+pteD2+hg~8;casE!QhhC#XTD{*q=(*#3zwN?_@Q^VyPG&(J<23Meyuq!{X@eOia`(&_@NhZ"
    ">6)@0^w22$IN2Hgt&z~_6D+3u&@ywG4Y_*g33T3Ih`|r-7hO9`ETbN+kCWd`wBkqWi~e-2n@Fu5t&d;%hJ7OSD8A_UasDEDw8p$}"
    "{yTb6J@om3<freOj$ROiu5U{UH2a|$3Uz!STfa@Gm0OKM9ph*u^Zcm}$CZ`XkpbLhD#|Z%Xd(*zG=xJhWgNz;W5C+$eCBau_HDK}"
    "m@TZ=ZoaPf^fdNv*N5M#UI1{>)!{zff13^{58ciuhqL`#+0c4*d%XT+?Dze#e4!_sny4Sns#CVr-GP7h+-#S)>gI|IyCShT$EB>e"
    "U8?I&63g}y;rgbes-)(rwaL-O&1ZCQ?akZz;b3)lBHQ1s^>J$q?%18LJgaW6U|uxer31<VZ$GC=4c)Hyjny9Xs6ndRJ^7m_+2m03"
    "9}DZ*6iB*L8(XEe!=rum_gfT{;QqzG^*qN<n-#$S?(lr0A{{S`gV>3}QfyE-G8SRzC%%mAH0IMJYdfl$Lt}6xpZ=KdJ)t8m_ZIRu"
    "PqY5v{M}Q0B{i?zew8l_frjn!kK{LZ_>Na`Dfs0H&y7W?I@yrEop@p7CYEoh_JrJjHt*@lR_^8tj~X+ZAP04P;I^ENz5{BW@w_)*"
    "p>GG7TB|*p(x>HO(25n=j%fopq(KolNvSp<PR!6r%{2B^BjTZK^{_F&^}lEGxz+l?>TffX$H26hPNQcaf8X0GLUh_6GI87r@CH^R"
    "4L>MV)`L@Qsu!|cFfy1%9m3DHR<VtZ-jzo0VD0gyYV@7o-)zjkz=CV9dTX~nWOv3?lVjC9k0Rj*lf(i;hplBFEj6LYMu%^@l|)2d"
    "WEp`Mm_?p8GGafD<HV1nG`6|8ocflmP3Cj=iMU&js@p?!B(V2B_7y^s^^z>r_8wICpJ$WPVB4&JBinsW-S`$?QeUM-`h)!W3p$L>"
    "J*$q9s6Bt7gbbhmXHPF3NTlAI!;OJEG~DZ@`sTy(24;t|`NS{{H#A86|8|&8T<t<GAJ+C(TB5m_t$$?cJescH-Ik(a7+xTJKlQ-S"
    "rDTmK{m2XqA)+8k6WxJG^_=8>1xM>Qc}U?@96R!pBrr@7xTV0T=Xx?stiUl6)!hP%Y&>|1%>mQW+OU}mZ)>ABl_FBTwep9(bPj8K"
    "6#PUo&)v)O2TS#}jlAzRbV0VWNh)h{x=k#Q&=W_1oj{tg<HxQH%2kIc)UOEBFb$lP>+e)Y9M!p&cA>wYgm_~nU*D{5PpG4`v>l5d"
    "8+Q-0)kQ^TZdA6|mLh*T-(i@3CH71ak)i-M6~Wgul?J51H2u_xxEhn1_HFMfj-u7_;ab%wy}JEtw(;<{;aAn2ciGY=WbL=%*G<j$"
    "^mTTym+jtFjeZ(0*RuXS=w-zzy#H={-R4$&VMkQJA&gRN+)kworLe3ZG!oTZBfqx};(T(j%{+QMfX}r_=~bklBli+aAdA$b9|Trv"
    "Lc6%BW2RiJfZ3DK-a3TR(EX37`PbIl+TLV7)(d9FN^CkK4!Yl5#oJl`yV|?G-==#MXSZFN>-&|+m9T)emB7XpOS6**%FXqi$nt#E"
    "=p4cf8*yh$OLDe4*65-5a`&k}Lr*IzL)xqR_tlh$;{9*vhZ&$mXxncq6}C-hS6tyqYEn>SNJ1lx12crj1Tjl}b>{qTb^CtSzfEo6"
    "cj(|Z#;)zn5yveqQ`4c{T{0vGkB^ZY48E%EEz>!5V$1#7@XOzN=rn74c{fGHlfsuFzAp_+g)N~SCccr{kqqg7EDCRHLmL>Cc4OjE"
    "eZ9YAJowU)&(b0%FLijPQ!!IlI+m3{2NcVcK?w5?6DpDjYK5xHVCTsY_UtJv@>|aWp^df4?Dh+61+@iuIe@K@P@33<-+CUD*@KvV"
    "^<{PM9tnvufc!}te+{`+JNnO_!EEw2iSg7>eU<)Gy`uJvjK=6={A4?Cp?UL>5yA%#o>0G*CZuW4T0Z1i0JTAh1)=Zyr8?XwOxz?5"
    "qQHbaI~vkxY*m|np_)@bnPmOF_0?@sV1v6#nPE}wbci}*WIL5aI)Q7tuIHByKLr3FzycEBF^Xc<mPHxMDNyN9b(WEBZ5|y*vkVXa"
    "C*&W3|M`8Yv|{K-RLF1J(3xf&sV)fA9Fwk<IeK<X9au6d!VM$Kc2g6^yO4P30wZ=TPXrjzPZYd8bMETJ?qeq|U%Ytg#I<vmFExWz"
    "Z6Gck%@9Fk`ksKydS!;fE1`4)>G@R4%O{TKs=K4v`bKSaCY#-?Kf9Uj_h2hQ*6Pk9g0FoC+3k_~+OXmnVu06=fEvI_+1qzmqykY|"
    "ajK4qZ5Y6y<AtFg5+(v<C?*9<N~JNeVY(tVRX0V#pHLn7+b8t>BQNUx>zJczPt#&FX}7n|63|nmhHV*%ZI)_yqr?!vXd*OIDI`~-"
    "EWA+Nc&HQ6@OaiYsajXi_dnhu2skzm9NlVx+opP<vkT+~3UZ+yVDm-65h=FLv?EgIMr!a;F_^ph!*SL^zvds_l0?4$HCr2Koq=z2"
    "kcCZyVcHejkZ}?^LGc9%Rf_<3L3O|!b7@4kS?<}U+R>X|7}5t;cC642qGCwL^JNfQsfZIB48$06{9X0nkU-Y%fHbnVy>Maj*);_i"
    "8L};B`;SQ54epZT0r}}8okv!Gat0rwHcr$`{*l^LlIp|0{MI4EuP1rmJB*zj?B^?swfSvoCbakpnupkI@7MexskftU33c8Zd6942"
    "<iSZ7K-v8Z<>R?##S9>|7F3N_Dz&%hST9|_5{GW6`V{1A({OW?3gUj6P46V1-&C3}A9|;qDcZTYd-P}Q9Krd@7B>MVm5T%huFcH1"
    "*wy{QF>0scIyO8{nT9a_rP8~IN@V@mcLDd+9aemcM>f7*-+0o_W~xKuhDjyWeh9C_H~a#gn1<!Rh{jPMrSH0`oxntW^+h%@hCQg0"
    "x3kB-76B&`jh6dB3+09Z0N#z~14{nexd}&4I;bf*vJzn#F;x_JpR6&4<_998d$&^6fnjTtI>@ztQ%Uj8D85&9P5iuO|LVyO;hB}d"
    "u}mirv6Yx5-^*};mSQvUt<>;T3$&TX`OF9W&W83#yKHaf3-h$qFAwSFp^Y(^y~h2I)xD+ca2)JQ%*r|r|4`OO^{8yaVbZMlZorm|"
    "Dus(#2rCYwz)cd{H_epI+sy6y_?m8=c+|@L8P?LPq}V(lhLU*N3Gk%>ZAk|@EHmV=%T;*i)LCU4_IMZWB)9oKYP%TT2~i2*l6i2;"
    "OQWWaZ`snZDbnC2?2^wv&Nlj~h5y2My=N@z-^`Xq$;$%1WN#|Jy9rNDBLVHhwG%+Lnl><$9|Nida3%Ct2hxb4YaH;u;d@c4tGlwv"
    "o7u?Y+TMPBc(*=svo^m<=W73p=fNU34BWtp1KadMm*Eq2E$ki3ZqJfmqT(eV`m_Drwmh$}fa-JJ7#!0~ZnxE_mSa_X+lpKx0gN*X"
    "lxRmu8o}g5u@^%4yk_U3)h7jzTD+gF-&PinEbh%Uih}^Gy{Bo^b|2UFALI4v{_XnV0RRPEA@JlOrj5PMZ@$fjms!C$Z7EL}ND2c="
    "-LR?5q*NjAxp1W<a3{PORRq_%m<??8JE8Xb3d}0g4|_<n8(vdg%kVdB^r!jDh0)$u5*3+*blajE+oj_<E|eO)M?qyY)Tn@jbN-NO"
    "+HMY4KOS;_C}FqPCc>;(eh{0MV@j_S95V%%&IO(yQ~8Ul@9%>Hps%89OCuM~t^f>_7S*H}rLs^XgyhP^wk*Ssxy67waj*PJ)#b3="
    "d6eead#_@~rs)Qe<HSi?t~P}N#)wg9T0!Eg`yiobe%~J|_Z{F<Sx5OzH69Q~#ffas29~8->QZq{=*kom4{XP9QrWy1;O;^;xutSX"
    "pK<TWuC5MYxfLr8QVBmVvTa#9M`cT}P-rG$?8&fs;e_hun~&XY^vqBv8}_YK-^tb$n@59mRD#oCxkkmJ0~^u<MoUVExDCg^EMfs="
    "5CnW44-5w;gDXdaFOOIEX0wUWY>1j5`t6OW@G5|P61dq6KIy=ch`==>nZ|zNnO>j@J_)IiKh+Fv(m}4L;|kN%hCV>?!Mfq~d}}Lz"
    "zgfmBO$)dR&G<rnmXX43itX(_&z26dk287Si0a5q&idgv$?w6WzT87W8Tx@STAC>|>Fxl1<AWuIX3X|z#;Amzj3Xff!!Mo1GGaGK"
    "Y*+~Cq+Y@mh>e@nx-EOymn}e}9A^7B>w_!h_|GSiukG=Cbh@4OP>ncTS%JG039182?6}kwA&9-$!~S7L7N51Dc+Bnqke*T?Dn>xW"
    "U?GRknJ*NguF!mYx6!aGgk=J_jcHIid0|Eg<UC4*ZzXY<ax*lTZGd==94mN6>gxSgZDAk({%vLyKWgWcH{RYxnr0>SLh3$|;D2^0"
    "a&0*t%nNm)5q6w5-G@>e;>OLM`q~zK^Yjb)^4&$e*!ds-0S3d$6))AM7wQWOD%M2K`@{<su&Qp4!dX|FF51lt+Pe}tUYfvV^*<>P"
    "hDQ}Sn3W@J-{r<J7?`?9aWJ5^@QC61tNhs=R@V=XWdn0Gb7nT#46Cni)IUCiX(aQ0Zyg3Q+gehuR1crP_|faPCbPwR5J=TC|4ZCS"
    "(8UO2D5eCyPw6m!Vz^FhNbpaPdOjal?&6;L)SZm)!=aXE`ScnUJ#rX6pIC;ppTB&r4S1$1mk!f#Dv|Jg2Y^>vW}yQk6Y?Lsw(q9^"
    "*OA%WtW|iehn&dSp;#14MYb^tO4WvTD9pf}b`?I$ddc|ZBeV7Xj}T{)je9H2R;(b#W-ow005i4vF0M1R+K0&<ht3Sgz$2z3OUgA4"
    "B^7nMA*9wcRqIO*;gQiA+=Ut-A-eng_x)aK!v^1{8HDL=heN4e5y}AqBU}*Q4@0wbRFMvPIiUeJBQ=AFJ2GZN4`|HA<$r9|W~dc7"
    "yxrlQZ0NPR4901zz-`;B1eRk%zm&Y)B%q_zF7^R36EWDP@O<wFsDLK8;>#|x$?<G)T$3@|7^;8VP)Md7LoxZJZB-~7;sCJ#(|IM2"
    "h5{rqHvL#cvB{Cq;g$OQX!Ya!+Q?eFYFzFMVR@Apeixh|NBU*JNTJt2z(+}KY4a&xYW%&q*~02}`-p=D_r?u8xM{8#1f>JF7Qnw9"
    "Mq%PaGUmQ~%AFuU!nOfo3X1~QD_eO<!J?_<-}fJVQL^A;BwlDZu%U2V3os=OGmYaE5X1MR>T<30Z|%uyeRUC2*TFx9<gz<slyMrF"
    "R|%IwJC44AV^3;9-Ik;9ZrhB7Biss*1|3iF3N{c49oqA#@saDRR>UXIojG@{^Ww1+XFD%lI(6}jGGd5Ikc6On3aBiK_@EV~h9v=("
    "EC{ou9H@mC%AlyQ4dK$(h93n66k!$8s#vg<!g5NE4;|1DZsOZsEQ98)CQuR_RaY9Fkj}fiN)74s6!bbY6cn~n3HWx!&R@=z5xu0e"
    "E1ns-b}YkU3Nivtbwks|_63P*-Hg3q{Gl9d3&uf>TtA$HCRg#0+WaPo7h?w%ouZ4kIPaAmzRqtw!hhm#C_<~EbKASkR3__gWoPWR"
    "c^AW~q#>NC#1vMUnbR;z2?bK)IH|7BqmaSu8j%4!{PeZTWfBrv->8i(&=08i>nn&o{h6{z{cltT8Qeyf;P$jT&_MLEe5(>+)8Rps"
    "97dOpC%S$t?Z^&NE<`80`jON*7yw_d{!?j7BGJ@C5aFo4`QI~NR5xV6LfeBqi6b|%irh7<za@iM`ljn7HeW$OSmv;gLJ8Exa~k+B"
    "ALRhw_96rvz7hW{<UJ3v!}qYga69pz+3aREJxKpa5aBUxi;4qsrmS=~;}_g`pCTSI4voN}M#e={+Xy2^hR`^EWT~@4oi~(^0>^?%"
    "$5f|K(Y`sL4d~;>P7=W}EU{>88*Umn4xP<*xy@a5`(Ewt7^!uR$2JBhsk&itnM9=J3@Fb_U+iJD?fYXJP-t-kb!)|dRRyJ`0e3nK"
    "(-71SxoN9XP%4G$wr$ks`F_PsoD@bV4uw(f<V1~U48Q=m1o#)<M>gK*>235(0}At){ulZs3abKj8``$x7;aE%_hb8>MNLuy{E5%J"
    "P~BT>_Vondetfq+bwKpsn|x~X^VupfJK!IM+WINZMmgGFd+D<E5AR5fhYs-vz_5*(ty<rT>aJf~dYCOdqe1XDi#z$)BDMbhm1{R1"
    "_SOeCl?#^beW)KkQoHdlVvUAFtqh|WE|3oxQotq8lD3yvRzwjL>8lR%kD)Z!<)<r8Ro8D|913ynKCdr7uRUGQ#y1*sFKf%a;9aU6"
    "I2fmSvCdTSGo_2*NGVTF7ri*`>o<HlP3Z%+rG6Zj`UJU_8OBkX8jg>>W!JE}GYl0;2_dNKS8d%*_L2qAN-8L~<OiM?c%?)5u`gnH"
    "4yIxI5w|tVCIN+q>AITj-P+^|U2?HZR{}IcUc=+HM@tYT=JH4R=3YKFn62&qV@t6nDYxw*a`VXa?&5D%-3ncG@MT}lx2#GKL(ySz"
    "u^E+`1Q?J3TZRy05eI_i_s^a&az6*g2^VhnP)-i8{csTf3E=S0o^c`v*G{Mz!I%-_Ely&4veiYfI_c)gXZiXjW&1ckPyg6@oqu?n"
    "?`<|Yc6k<m56}ZbXm_<)chPM9F5BaNvts(TfKjDJx23j1@L7O!W#j>RM(XI*`gZ+rfkRsNDa`-iQ8Q!8@K)IoqWa7dOfgf>YOe_$"
    "QE`mONUYSeMY)3(6gNye_2lqllkcQ~5K$);fUl)@O|N{vhc2ROr7exNOz9b31u!wS0?11NcfHUPeu&{y19mde{WV(=A>n<g$)*K="
    ")~3C+93cN<#%W-hDZoz@q)`$zVU7w%s%wg{e;RR6AMM#+^Lsnl&9`~~(`ID_Q%^<XoOa~0J*VOYl!5cgNgudRNnlw4)*)Q(;Y;aq"
    "2!HDWoZ9G3Xry{ie{Fs>e>|w+Vw>VG73>vY1=IGxxg{6Dx7<W{UKkPL0d!O@g33RTsIWw5iwpIqD=L}TPG*`7GL4E67|;kQ=<k=>"
    ";)Qg~Q6|(oiGqMCaViYTj_+{s)8YI2#;a_6qTV~LZhLH9MAXjHf!l^vI51Hm)!~#}Zm_gxd(<HqJ4v!xdo=^tp}d7sSNt}?8{t(%"
    "Lf*O$TU$Em?8kNzJ1#tY+YO^A&<*j`t!(+|EW||B^(i>h*t<>f6~2b1F-J|+J+ocYy5k)#te77~ltA=Cr*!&I+CfOiJADtHRUG@x"
    "-sxPUK`D=+vHH+-KGKtIEvpI+Rn+(?-u*(r-*zf+%i*X<m}9SW0Nr!FAWb|g@(gU0t!+DLti|PK${$}2#dg>Oa#Ff*dM%&aY@>M8"
    "J^|gQQRq@$gSu4|n#U8Nu%u<U)HqdTfVdvAX*b{qK}9Nkw|qybKMEA@KUbHOw1EYx4Jvek?+c2R`hg!67}*yN-B0gR4XGKcyZ;tn"
    "Ru2yALkxT2uB`54<D055D_dC4$L}_tJ?c`aR48<cNG?38-yDY7Y~ASOe<Ac?1Er?Yg^loHQS$Q*Xcxn9C@Y)>&09zg>celbZYmd="
    "c!_`0_wW*rQ7Yom5(UcOJ<M#@4{uWm%ltOiEgaQiYW<c`F@w}JqZGVjl&U+W46t-Ruu^LA73jTfEWE8xEiuxPPJ2xbpe2NxMsWx>"
    "{iK^T-V<;*(ln9WhEqeqW7)vlY;cc~#)G@{gBPvl_M(mC{i(wM6o`dwV|t~+4cD~H)C*JK<~VgzTeUyW4#%o{qxs0<S6_Qp``Qf)"
    "ByddEq~bJJl$w0nQQ#ydr86T{&7c|_|DUQBOc{vZ2JSR3V{8{^wM4}-Wg2^NO3jvv>R(8!5!wJjFe4)6yX$-I6C#^Gs7;Kj9nE`|"
    "8a<C-GO(4zbN8p}Gn48X>wICew)t2E=s6<!X>DciOJH@CPFJ{HS>7-7uB2wWsY8)BYQI`4&oeCQerou3Dk8ocMJ3v(Vqj{Zy8SDm"
    "Ngh61yhqT5FT!nSvYHT_46yX1;~Q}lh~k?pnMMM@!Uz&uSlnSyNjHfS5D(o8XCCEX)!)~wByM8(!VS{UDCfwjTEjEa$i|y#z_-Rx"
    "^+UEeSet&)xP$4=acq|=9tp8PflP0ygjll#jRO+RyOaQ@M&D!`{i<5?OEG6l8Wq>GQ`0j__A)kt5dMq_j>U}FZOMinsM{vM|M|k3"
    "+TB;>c%9$AUq09#-cXXHp&iRo$5JT;FijeOjF39DQ>t^v>cjflgLXw#D)D6a72%S3H|*50OAQcAS5o_f$PHaDRCj@}4!d&sM!Pfi"
    "oUyU|O6tZY@P0@gVv2Bs30nn!Go{|ht`TTd(zN2Gx>}V}P$-?MxIz7;o!a~wUG%&=Q19!>KF-vhylLEgj-Mm->uov#b{_9=sHz~c"
    "gCv6SFiSm9B{<GEJ$R*-LBT$@{ZvI=TfUP|-l0hC@OVDllP|n#%<ScNH|z5waKaatfi?1>**4}<WshA^F?>3e5KzB?f~c-cLWk1w"
    "hVR%GXCU*rRfs*Y-O{`I^381RQRj{3alN*kVP!>9TRAhagddmk(jst$5xX(`i^${q2+QXkh<EvVLS>N&s(t9M?LBBp^FFZ1qjm)V"
    "-cb%eeTthRr!o})1ZlzIK*1ulP3nteQ!+>0P6lbBdwUjMsC$ug0=~`h1dh>{O3#i4Oqw+!ZUt^aWK$WfFAEu<gng7cF?A@A5$8(l"
    "n@hF5IelV6RrqL6p0C=aa5lx>`0nP~{ATUtp>o%iH?DaQI0-)-tsEg^|D2o+VPNj0IiADWA5j&^st&ykZ_rUk2%KASTuVf$9a-h}"
    "M<M=;y0^hXia6oRvB=BWKF}rK&8bX(goj5BMBmas0OIPm*uNTC%66xfE~_3sfG<z_t9dzMn=}-M2W2HrQfb8jv`MM7kh<By5lb+Q"
    "#0t{_*5x~gjh;ycbPx3fnpWFFIun39a#JclOJVb!QhR>OAcL2{(UZP9HNx3Tb>~v++C-~8?>SOdT=@9F*R~lX#qLAxm_BqXWkn3z"
    "Pxa+2Dp#R`O>Kv?J--r2s0R2>!m|qm1P>~pmL7mHQK*_O>f|pKFtS<bKJ{l#;h10YZ=hivJAx|!RN|J()q+?Ck`oGM?AZ><%kfj4"
    "*ROqhtl7}M{V@$kNC;n?m;i;5C+t$~t?9z$gMpF0?Q@M8-=qGTs-!;E1^RSTcJOPqu&aX3x)@a5^@qQqT<g6xIE>0iP-iUiT`CRy"
    "OnjS(?}bNDA0S9m!iL`|cEk?U2YdL2<!1~-y!IIpGDSh+hq0AdrIu@Og(5rgT{jM0UpB8|qVy#xlc{A@-z(Y|a>1DhV%vcyVFhu?"
    "y2XY~W-|0B67Cz#GW^vK&4j`1n$nDU&#SEepk0$AW$;W<fiFUZ8x|l)slOz3zlGNdc<T9966s_S(Qs|LS=zmHz_%Z1g?BVA((Gz)"
    "z|*%w0W0NLu_&J>alq;T8ZZWeYohY`kCbubv^hCl>Xg{}B+MlJJh+oT?XSJwX}o-+wwrF19J|LA^#jc%&+OLb=jl_6%j#1q3Q8Dr"
    "cS0vEngtInekf-zxK{oD=hy|E+e@jtvg;b<11Vk-3xh6bF{BX~vATMfG9>x!0Xo_?F_!m!s6SzAayUylu%#V+2v656x7Qrh-8wK#"
    "*NNypqSBQT!gZ<oLIyy(Y1q7ghX5;4;ptqqzW0SbHrL>;`W0?`Zd#?xS?W5}=FKo-I>;5p8qHD?;|<(~F}iGY<vCdQYcfl-YwC^q"
    "CdJNF`mkLySMq!u->t|bj;Kp*Dg6~mxZ++wu7>m&Sy065IzgC;M}R97BcZFKzHt8!Il&QdvK<>zlxuB77^blG05V1pvFtHQUZ}t5"
    "sV^+l*H%<DWwy2tKUjt0N=jlvDS*bz3LFJm^F}}Zo>k^pZTfzF@Exgs0PeeUwcX_s*NC<%!h<svIdIkCjfwJ&M~RULCl2AVLK+3<"
    "H6YB?S+4J(1_iX=qY95m@K!&tyELJ8gyP?agKW_XXZh1`<xw2Mw@qO#sVfa2jmS0Pay9|#K1_uNuiBBk6;0GIxvg@XYMo8lR7W>h"
    "0LwV|3kA>&+ARTpHFRCeHC%W%<@*8B$c%zC28{45zKM&HQ4{xRL7b1mx<P$)ZFU>uLe)sV10V@U%nnNjwIX50hGV9}0i#Q91J`)E"
    "n2+46%?#&b^ZDIL3Uc(VsCy}?f`Yp8nqRtY3MkeVMgTu44oiowV!Q&xEPW>uGU8jmh@VDAD2fH@4UQ?Vm*}?jHhX!$x_`gE`b3@i"
    "YAP|(PQR+69Vm(HIUNmb>WO<>`Q{yHk>7@2DYA4?<ZJl#Z#~oPY!V+_Gb<v3f^wmKW50yt-N=D1w%s&HBTK~1I$IUtg&*7lnIoLk"
    "m_5vvTb$2{hGUosM5Q*l0+wvte5TI$mJKx3EpyrkvjgCQkySCIY`nMr;awSgfmQOyTWW!do#2&I1ciZUwz!c`l!eM}&&MX<w2bZ8"
    "4T3l+7lMV<#*9kuAamS?xE$hb=Cv0W^11seWB-Rg{6X~yXoG^_@K=Nl_r!JpgG!BJAtWNCd|?FDY^AE}=cqa{q$IT2{^qFT?@-%g"
    "M_AAWAvBa-0t|5cU2+5LFi8_zpWQ1T-TRV<Z5a@25mVP>Gb#CsbUa-q(zOE1F&%Yp^ui0SHrlQ|T~{a2=&;)Gcrzo>Kcx6B@9BZ`"
    "w`&8fvIumpNf-_cMqr4NPv?3DxXVj@>Xj)R70c(7j(p5TC1{CK51zF09&HOIJj18}b0<z9A}8=l?k_wJYCG%1Mx1yatBd~iY~-Cf"
    "lgq%Wt@*ZWuVPuYnc8kC#v!1dVfYN<7=T&^_FPYyZQQLb?vgY<?W1;8R{L9!ptCA|V#IXgViJ@t^fD4xN*TqNJ)l2Vjj(CCQ+ouT"
    "=WcCpKmpFi$~2LNtN7@UBn;K+M*aQkY<;>hINs=aN|MqyMrWvDfhTWcUeF;Fx$5ixLRwFyTH&*WE}Sw`ipWg8^2LH~lmc2>agvCD"
    "qdM~sm5~AJ<_z8K+QfQo=^n`n9h&A7{8JBAI75A@)mAKBQ3)|@4DI6>C4^*zfh{a)+97s9MCuOB<>rCN!_};x?x&Ui#amGT9w=fX"
    "lGJp}Brx@%deXEbkD;vEC)TOIS_k&LB279k;W(vCROChpwZ8?61wq8=h~c;S`t%j}k)2T7jk|EPCmK)S;I68e8(yS4MB0UDVN)wH"
    "m82TBYx<=OL?p?J45gP)Je5sG^G;5Re{bpVURzH7Q-|Th_w!=v17ALkl|->8g_&CL2-W4h)IZ?O+iV?>ovVlUp44|=>toT%K_b6="
    "cTv~(<GbnTX4|C7pF2F$u1IRZ=-HlYr)KG1!vw|=77+F}bk$9wT#uuG$<;r#EqwnoCx(KQeB+?B6vv`6Y%BIm*Ndd;1ikkwvHkFP"
    "ws@D4C&S~-Gn(w{HG`e1-e_ipaM1Xm>J<U)qpEw`-uVdW4dBiLeRx(}>P79r$eY5Wz!cqqBJ~;b`rs>)lecq?k8|z%c{eXwGb%<1"
    "SC?+^@=B1;qjsH%M~dH!!d3>7dI<1gR%HTfFL${`02NHNIUG-yI7-W^*d)QW^gJ_-O3kiAGxmj%rgY^QSA{e~!!sYMd(YH?vBs<W"
    "`S7}`80F*BTwk#;o{c=A;Ct@}@~2t%sQRJm9@%_w1syQMt{%Q_re|LOp}ql@!5^rRRfs)Xeaz>XpSLaX0t55)n6?9i;*}f_$8lpj"
    "4Uz;P)G$=;YX5EnhNzh&742gSzE_ET!wOQ{j%B%~#7^j@QL0HcY=Z@&*&Ah{r$7YkCn_vJs_$@?<bV$i5@_jPulKD{j{aalt;cVF"
    "02BKW`7R|KVt7`itLCKZ;^l;{3bMjb-8{hcIb7<Y+|ugyE7GWDdkbSpw-TEP-5}=B@wLJQ3~h@V${H|}LU6#Vx<|$Ka67Z@zVewl"
    "7{+$>?X40cvjXj$8Y$FsQo6$vb{#w<ZMyHl@;D&C<v7hQ2hA{~I_u8_q=N}>-nihDCYo5>$R?<xfkJpXM%p$3N4kZsIJL~cN!-#E"
    "0D%eomBgMfUBgLLDRudf)ZGCvZYf4P(R98Cmh*u(+;658G35Y^I#fl`u+_tMXZjR_8Wl>oM?eOp`hiqJYo~N)Qy2+#sW=}_tq(kF"
    "YM{3t0g$UZj|gb)t>hyI9FZTZJz1?DKG4W2Te-{OH`%^`+P5o?(uofI!-5cT9E3h7VI)94u0za3$lxQXIjV{unrzHbTMp_=Qazwc"
    "p_|;j_oljiyD>LPko?)5+Qe4ALC0Y0n-BA?+sbBs!K%~7(5VYmsp?oIb7KlJV?e;J6sikHzByCBb-P>-V0<Z~=2X%I8w$tYcS=VI"
    "qQs5t$d_PAKzptqB=iU~HZsEXGIy(cOQd-=UNs%#mjn6S9aX9RFN&O`<5e(O;1ZyPuvD1`1r&#{r-|c6(h1bTk-pmUxN^_hsb9){"
    "8@>d%0<4p93Z^XN-E!zuJ2esa4Z~9@tyW4<xd`nWuw3l$DL)~S#0+F9L=uOV6~v}5EIUkX8R?@`bd_QIY>P=1NvW`?VA&|0NU&l|"
    "HjtQ9Lf5NuwsK;qy7Mj{9;Ip?=!!?v+3IjUa=*>8RW!;3868MsS}v;zEMJ<w<E5mZe2!z}PoHNyd!MHAkEY$bzk&TXD|B%ybu*A@"
    "`O;-izywgMY$@Tb(#EL9GPTE>`R2pg@O*V|8V;q(fKv6q)7MmwxBIq<UX>?3@SZ9i#%||Bv-#nj>h`9pt{}yKcdRit)drR{@0k@9"
    "*dj0V;7i)20t4_nfNW$@jMT%Xl#9V@3;QbfstSSI1$fD|aVfwHxD*HFqqT5$43jD;=*EP=Q>XQJ>6)bZ-E8&#mkw7_YC*)YWq4j0"
    "3(6#-gC`Ch=#IH&p}ss)U!KU8Z{vp&_Co_I4X+er_VTb@QiM>f>zNfGpwJ2}&ni2YGBP0tap*!%nko0tu1&wl=jcG1%5VY~WJC8G"
    "19vF8u)fhQS!e&3?x=PF_ho9PVFJwNr>#>p9G3(TCkF-CaOgqaJDRQS)Hj|qi$565KtE6(7Vg)?BTR^F@7^1A@W0vYi(AIfnHv}i"
    "1;s$6$=lG?bTns`^M7|YYx8#+y@$}@+0u;q2puBhV<q*&dAjbt)m^An!C<!6^R{0}3Acoyl?F~!Dq=BhieCg~3{35-^STqNe2~n@"
    "&9~XJ*XlG8@R~Y5XHtb3^|ER<vSKv<TvtDT$?`)Fd%hpb&^7UWr3(+>xe9o2zO+Lr`KZps9u?NAoIiNx;p_bUCQPnsya0M~yDK{C"
    "rJAzIwr-aPFaw2_+ObnItd6iPpJ2EHlp|F$l%*Z6@|(m@);~lDc6Lp1EJIeR5xIOpH<aQYEVkLc2aDmse$n-=Nt`C76MVK6yLJ@#"
    "p%Ghfo76=;6Q4CT0>J@s2odg1t8PZnD+J)Uo6#3)?0n0vz&nLTiz3%AwLl2{6#oag417$-VJGd;O8wbf=?ItUw@t$Oq>>CLkd`e)"
    "=o#f3O5!jDObd)yTB^LYg?*Y;ZO}>|hbRcMzneYd(_`D)`MY<Gz8Bf;Syk;?N=39k*JXoUJt5#PTYyHTi=*7svZKVJYA-*qIOYba"
    "uix6Bh@r{@KU*XpXYyY4<E^HD-v0t$uCl@HkSVoD?tpJo@l7D=fG&?MdHx1$4Zbvyk%&`xybOf4F<?Hnm`#i}Q=3NnT0|1NC<w3|"
    "xFK$7Z-lVDP#6)ESx8|x1$U{vh?+8|Wb2!2utQXWIJ?>C{Wag(fX_o{cX&LXov6(nkb}6jK`AE{s$bm5AMZC&=<e>n2x&^lq6{GK"
    "j!n{6BClhFi2xFX@Wc_P{rcX)@ltWM+QDsTyT+>-eYU1uc{|?=Z3<bj_<n6ZOHjIDTgZ?i#v%b>Lq0yMtY!X=AT2vWJN27S^0$vv"
    "1vX_OZavCYXS1Q*{16V>M15_g)t^GPyPJ*9M)=aVZ79145Udmnae^4@_0z;oQcuOn$eKc#Q@nYIFP0e}a%wks)GZ&XTOv4>yD@P$"
    "uaQ^T$b3`zuFQegp`D>7759}-fqWsF3DFV>6i)!F6O@iDdN6#c58C)PY%<@^LJfg{<5kM_-b%LgL7g|E!%>g7I50jS41H$m%jb)P"
    "0SpQ23^Y-)-0;C-0T?WyuIOelV#1rlfB`B<ldn9>-~S3{zRg<bE`Sc<xRpryu9x`2i2c%~*nS|O<WrDeU~sOC?AcQ%$mv-5!f-ac"
    "4E0XQx2X||*>mtn_r280gad?R?6S4(e1(i=wmzV8DcSDxd~%9HFN5#$hrPg8lua1KE*+FRAQ<h<A)JEPqb@X7XnLhK5teO6*q4ZI"
    "M@uYqf!B-u?D^m^DqmS#X!@G#1LWN=^e9(HyY~6$Qa-ZLJ_OX-eJD0F2}0Ag9j}x>N-es}I<lelWa9YE%nnII>)d!zg$IYU2VUP?"
    "_2BWBGsw0hDuxTE$?y#)5e2UCBU=JbdaeyL0E<gY<OpW#$OHuo)R8V$o|ISuXSZvv#22kg_^*<#iM7oza7s5eTXcttWxz`bOxPi>"
    "ZE@r=RiBH0)z?N^)sbF%2!YM1_-X2Srf(Nq9GZTTIB=CMh<nUoD0R5{;`cxNg}Uhe5VQ*e5cY#70X-NRX%Ho0`4T%9uJ8X>*q1fO"
    "ksN9M71}(ncH_**+_%<f)}~ilNu!o*AJ)dw@|^A6)nPiuY#!DOM}x#cTm(q~1VDfwK@vOwg5ZH05A#pd$gHZT{tN5wkyRDh9i=sc"
    "sijs{Rc1zn`{(YTe_p0MSE|$*97#%dJVo`?e#J%mnFtICenEl497eWsWjYNr2nvg+K;9e1R+JJ&n{$4BbGcDpOw=C_s`=T@{u%W%"
    "QZLK17q))bUBAMEaIt8)zXJiN5v{XuE{jkn5P_9aIpb>$>J~^5LP!DsOb1|ZkhTE4)99l9|I}f8U1VQ<`PGjiO4}9?r3X%5U7=-C"
    "a4GT#>@J)!+xy*J_>74>_-<lobr$wJ<F9?h_b-3;Q(7zmVH!j%3XG_u3809y5CVMU5Eb%<*H19pia!kc^y-IqFhvOuOzO$Vy0Z;j"
    "voEU)1c9B|PxaV1#&J`-@Yg$E>`t9G${!2+)x|e{r;6!isYRScg$hwsxpX9Plu;b-n2A8=1(Bq``a|)%tN?u3ojSwX`{FX}ewsEK"
    "YCo<7Qwy+_s{#VBh&jFgjAbP}e_>KEv~rj{{>9I14=)O+?%uApw?`!Sr3T<5GR!0f0I1v%wRxFlJkcC(oO4pa+#JJ*#fpJ#j@3`^"
    "{Vk+H$zucGj=h9gDH5JJgSr$PIiZsf?mq}gAHg~SK9D}f)v?ZEppbZHr+T)JwW)h|2mi9)ofG&LMJX90EraXSVPZlI1mQ@TGm#p`"
    "6s3M3z&LmY&JNr?(wxpvCBz0cURvC*e#9aZ=Sr6$7!ClVPOOSTC9=>_n(I^-YS02US_2k`ko?HNN(3o0qJS_c<!%!R&U}P}r5G#}"
    "j$1|J(K&lD7~kiTwCne%Dvh*}gWY<X$`bu5%utDMW~DPZi|?2qOK<%Zs#-4X-JCocQR~O91&QN1%OX!<%|z-H$4VK1D~-ZPb6yZ9"
    "se82o4$7i5T)6q=YWAtEka$ydU;X?`(ydbphYqJQOr7snA?K+OB@a!J1W7s2ts4rhOfREi-Sm;gXn#ZTM4&X6lFA4U7}RM=<ADH^"
    "RVp52Sr*#ai!B8@GeV$As#t?74N(hQJ0qSWg=2Rmm;^Wk5c>@?xYrAq5;&Qv!Kt5aqr;s%#vfV+gY<5Y(xHb4y*3u5&9LtTOpViC"
    "pMlTP4B!jwNdXTr&<eJ}9_FnM_ux3$?!(U6VLxRcygwpw)V6>)K$Z?>ltGylxlZ66GF>v=E>=z1gscVb{lb+$nWW+Cxnx2naL1w3"
    "1EV4pF|b7?ga}yD!uPgJD!22;HuSflxebkn@TkAN>(6ub#fnW!z(ZExSK-_>C)td!t`I_Nkp>uBrs)t4W-1AdP&}7hVzZ9zO9lAd"
    "+1#e~Da;hq4=?M@!)j?2R_wcr?Qh5CyJP3wD^vpNTqCs#)e|mPTurBbZ|MkmY%na67l5ftJW!4(0k~~|ZCXSb3rPV4ZRGKB_vzGk"
    "7t?(b^h~udfrSc)6RgAy<tzNcnDF2-!lwhs>(bf`2m2^WhQmbRB{;HLR*!q_uy1z7C?dXyxxk5z1&gxW9s3^SSy&{1Pm8pW#F~K^"
    "=k!DG!S#UdMI7^4d{LY8)%YW%Wv(G@@|K;6h(yP}*ixhMF+YyZ;r%#RaC~Iq{oKM~nbVIt8z;T-J80S`p2ELHWJ8KfO*xlX^`q(|"
    "TB{g5RR$;6$swT#X%b=pXEe9P86+5u9oBcASL2^MuO=<Nuu*!oFjF01?i0`i-g%?{BD_Bs7#4>Crs_~$#Ze9}O`b@tg~C>|vakd0"
    "-{Hdmet0q0J)P*DEuy|H7?Oie)RQq|=a2p{>--O2{Om_zsAD8uE0e*_4;{`%E^&B3l<_dn43#Nt2Bkt)##}#-;<^1VzJLuS;u1D+"
    "0YL_s3g;xr%qSi5ER-r|Bz|a<qG-MG485~_sYYfLu-4RPe;|c3aA<gA0#-aP(lUq~a-j*cQ0p=%bgCjF%E74Uey{QmO9MDCmP2Tv"
    "0*T3<0J#9eF0?WTlm>^MmW<`}eYW&(MGtJ{+>(<6?-Wo}8IO>>lqge%+<^%O-ZY?doHSkv;!E|OKOD#&bzeLMK;+BoH^f>h3uS3u"
    "6gkfwn-ye%j<Q7P0$fu;2^IiNoo_zX(@WL#ZFD_nOHH@J(Ku)9yNfBG-sBfQ{_n7yQLLm0A_!jK$T}QO0RcV(6vd@BMvF!Pdan_y"
    "_HjZfK!VT{b^J_WPz=-Qo7b5MkQ!mMW=X0ELwuS-k3N4~y`xB!2L9R}t9tfX_4Ku`ZNn-YhS*am5>~3nX?_d=A_ox{I?#Z#=$<#<"
    "V7XxNRp;&f>g>K%d4^qRdD@(HUfdgK^H%eNE~*~_7^<}x9p?a1^3=5z5$v8M4AUSj(lnGr^O?S1EgiI<<cH*rFMo;{Gl+FwlAIr`"
    "_3-@*odyu>NR1+nin5X%6G3*g2Tg`R5tac*(B`YG<Q>irMvmlVb?4kJ7Z1AEkFl0T<uiW=0_6=uSiLag5ku)@M`0We8k{-UBT-(K"
    "5%IZgw&&*Ly!&F}-&d`EM}OGI4{N^^D+Dr*Ql0^jOiSeG3^p4U5?R4u^CYQIPUp(uH`T$lh3mw>`r&>cSpycaIM5uTGRfg6J2jpl"
    ")KQS81-wj=+rskQozCh#_^YnLk1zFmqxlFSNu=qkR780gn#>s?kbvO;D+o4JsKWM|!*;&AcXRf!`{EwzCQiNVK0O(TVUH-9NLYWc"
    "o2cCZCd%n-2!jL_O!71f1xu)Cvh=2VxYd0zesc;@(h>IcLU49|djuOw@F31}@bJd1ujX9f#EVcN%t%Gi$dk{^Vcrdy#*eD0b30`K"
    "_m-7RC1$5>zOsxLOdHG&%h1)cGpm?C;_zS?ssjoX1#T>-+*>99GgGWhmARr^Rp<W4?&WhhJfyxf{T09U^WP(B_0RwIe+m-(@eiE9"
    "PLw=N1y2>uSV$ZKzlb!-97RRRiwxoBkAM72q%~lF$N6$^?L+tO!a(At4|_Z&0IfY%tzl1rvo5h=a_GKwj{OcQVFn_kjP$5&a-nm7"
    "6F{@eKew@+MRUYO_Ys@0Eeql$*jf-4CdSp~&m(Cdo(D^cO1zW~TOSfs_CLX2L!>#G16b9aKLpe9Y~Pj_tHm|T6Swpp07zg9t(8F9"
    "H6382S6|bl8EUj1K=46tg76s+1uL9IWtoJ9lf8?u=vW|a5r?OfR;l%`@SDA{`(TAFh;16BNUE`Z{~UQ4L*$P>81J26N^g}?rORv0"
    "7><FyibGKP8}n{Z*;oMX%}e(-!IkEDAW(P`{z<!}T3WU$9`(^gHM>v11=%*;gD2JWJs)4srU(VZi#T&yW9N7(osy8ugOCTB;fQp~"
    "0QV~%J2z+dv3;Pw{UChrJ$+nno>hChDDQDK1vlW^C$`&Ggt0OO2eb_bo)4`yY<kWzKp>dpG`X^RY*q`wjF90C;}Bl}=OItrwj`|6"
    "WfJ?Y1AI+Q4sPQSm?2w`s+TtF?Y-(?&Gyz}b#Qj0S~{sN9$*e|{UrcC3}Tj$!)XV9U?>CO1{}b96Ih5nJtn<*^kntSi+XOgI(X7O"
    "AS&In7u|1`tAhvdPHe)|rhq-xfYh^aJcCTjB1#Oz`c9K%nTJUhg4>lkFots0;K;C7k2E^_Z(4YzIgq^o7=uR|BV%VCI|OdBjARz1"
    "@WWAR8bMwfy>Y9RX+8UhVXae7r#>@mA@GS#)2{|x#=6J>RWpY&#c`@lnn?s`QYG5jo6hkp{8@!_0DtxAb$u}df7QFi&hCr)Xa^^z"
    "z^UJR+<QCG+uf<g?%8IgzUP)+n8I;dd6B{<D$#)q!^pBk3MvHium^?EmbS5t4Ob0J)P5vjB7i**jAuEf(w)MRh9^o;0R(Kd%83<c"
    "o7+xj8X=XYFc^8)9hul18P{Ni94`ZFo<uUrl+=P3Y@k|iV?)X~>~{7)_)JElv8iHs&Kz?ij0<O)QCMb)0b~*JRI{|H`r9;WLxyqs"
    "6x{yNYUTybw4=RTU95B`@7nC4!!jPhiw{j~6d-mSsKShP1~x%FnZjFBnGl&(iK6tdJNCrQs13w%>ZQl-*c1QUiGQL|QQ+XR3=WR-"
    "askb&C`lkH1iV5+CoEtXF{W?aR@A*X&Tt(woeKz99o||I$PzYr0A{R61L}~e#;?2AYrf<}BkI886f8Oyuqu(Gy(SVNjmfd5$#_OR"
    "(%+8VZCY0@9@P)9<~HaiupYZ#d!4s1r*n2lN0`P$ojh+cR@AYG|AoX5vFOsD)^>C94!QE5u=#aFLI^MsSgQyipVpaniiU|sxwM2S"
    "h$U4<%IenL4SbOBx1LLgNl_uc3|${*Fg#Bo*3(fGk^}m7YysS9Z+(fIdiB${)Y;x7-p`N()lia9=W%V2khc-XU&q$1ss8KCt7`gF"
    "Z)|6n#(#bae}A2^#9nuxiSc)O1TllK3L{WeIAjnctun!}zZXn-$Z3%IuWtS5R_E;a=Hjxu^s=|{+2@Ffc56(Wa1L>x>*r;ZvoMJw"
    "4cis0bt6%V9Nv>noYew<5GLK<#%4q+m0N1gK#rqcTYx`ota-4Gli99LI~QxDfi#co<P$h!S2T)n3wxs`4y-f*9<#$0E1QBneEmUv"
    "Bd2EIEO-*{R^WvTBQ#PN9p#)%BnpCGEI*_{)00|FUEnkb(t`#Nb#u9Cn}TjmE^)%l^E<FxE$QKVJcbdXG7w@Xg${BgrbdB-1Vm=Q"
    "3COSnQ$tNo-;OQWIgqqD=j!pL?(W-f$CgKO#Skj80?uZJQyiqD`L4Ov3FBp&ltpReplZ~JgwcQA8kCTbTF{-GtQMc%63UAFTGE>3"
    "*Zh~?{QXaTXT(wjf&gqpS_+0FUNz)tq$bNEBbhM>@-_S3NWfb)#@Ta2ZNcgLfM6(DJ?8-q4J|;b*kBPQkBpX?<3I|5dSW~%!HuM$"
    "_LRviEA@MoGVGyf70a-=*;_s9Zf@cRet6iOeuGkDI3i}e_i6*Tg@-XI{Dn>#Ck4;&%?K`()5wCse*%FcHq#J;Wr%EEjbjpaFpKl`"
    "HXeY19G=tsTRq%DZvW&&@Aizft<B)h{s<o1IU9~p*fDXQaa1}=1W!^YtBD1lq|9W_RZ;fE->k`o6L>Jyn>g`(t!*d<*H$R(#RUVA"
    "%Ar#=DN_OVyyb=)PC9ltW$xKNHhrGVHquXvudAmxX0^JSwt;i+(f#V_cyHpoI-2rTPAO9+;|Kr{4sn7=-;u@8Nhkw|5K!!0QzTh$"
    "zOiL`u*#i@gFgA2`&l~xuCh=A)+roHFc{Ye0F{B5H7o*Sk&2xuxnLOqgIxRHhz@v+ay|lcg3<{z1gu7GL=+W(N?B=|YQmcf3@<63"
    "gg~v2*nenmC|?a83F0yX;4ezkBynaAmC7J(4{Tnl>?n=u`9%GA6G6@OJnb18U$O^IVQrX5M69^wCo)hHkw?fuOmdNCV2ZRm!p#Ii"
    "s!(y*ODwb<xnteyWt)k|!}!gjb?cqm+obBTQaz^k_v#qz?7&50Rp5%^=$+3vafW)7ZAU2h7i<LeQx!GD{biAtDu7#aW)6U<$N}~x"
    "i3mz?<&=dZ0Edog;$=OyaC17{*_<O+we86{QWi4`V~Mn_vJ_F_G$Lb}NGqNOMG}HjA<E*_QSa46HHBTJy~%~n`<c$!Zolj|DsL@V"
    "oY4&yPL`AgBY{uJN`M|E<2IkUxK_{a`n&|zCpA+s9O_JG!r8|WPCvv3YQc4u+gZG}m#<IUwsI)`=|MP~GJ$90#z{hP2%#8*+cl!h"
    "C5<Hg>)1J_GbhJw){*;i=OWZ`j(J6vaaRONKqQ`oEX)hZO>SGS>*=M=>$&a(V8sbr&L1><_8ySl*Zy@QWVkuseL98JeTd+u*DP4}"
    "*RBG|u|^_gz#TDHE&?vfK+8y(5@H@Z2+5vxHvp+;-qst$YP3m+lLgzRg7OsqZ4jZtK^iSs6F`(5<#~ykl&u@km>WZ#YGzf<Es*XW"
    "ysyq)bY6^OS@-a&^Kx#aYPrH$Lpn&3Am^^OD@5+3o>XFsD1o=dxdy8vy8hvTBBFR;L>!iQpHjK0(1MkK5>0CIJP)%0BhShwe2<rB"
    "r4&Z)dVCcH?4l?tQQ*y~0s)LEz-8vhMhUGf|Ked29+KK~XZ^DCXdQ<|ogMnnN)yolVp2LXC@!9|$nnW=Mp7M?VZk-0E@J?BH>XeP"
    "g<ab!baOJ(Z=zeWYR-sd;ElC;-9D~3^%9|OEDHi0JMP3}IRpQK1FND$smKme+N-7}yC2?EV;A<=__LY;m|a;!fzFvbYJn9Qw!##!"
    "P%_Nz3@N<VXAe=^{3&*zVbjIpYs_5|f~gmmZmu?lT?EdR!-0!5bOf$P>9U0(ooJLuGIhIyXD)CcGWN`I=?L;F5tXotGE7)fgheww"
    "3iZL)x(Dwpoy02jH>K#q)9Px9hD4%tIIh9wSm%6t5CFKzZX0^xf4RSn^MpPhj+EC^Jl5DXSejgiP6rw|;XnsPD1`ykqU<E$d);Xy"
    "Q`w$eD~9IH$%H26D&r<IIZI{WL>px&bXh<oCIXRC7LmFWQLkft2}~8v+PK`Ww+<b#|55#++{9Uub6J`+1jIGWUZes3n_Oi^E0f@_"
    "{G=%UaO)?<pT7QM;rl+~4AL-_oFUqAf;<RvWh6=#@gi(gRMz&Y@jEVXZkWCh{Mj1D?c?g;5%#Xl@7g||K^Dh4^U>sMOwbu7AwqXs"
    "=m9$$VFFno$28EygV;F0T+G4y&eCnmU+ImnR9Bzrw0H@uV8m(0p$_0-N(ZAP5TmG+F_c)!RI@0zQN8MD0*}V|lZIM+xnjqQcJ3bF"
    "{OHY->dxKn*c5gvoqn=|C5B^w`s7#d!G&WU=Mm45-t1U=BQh4CWn*O$Qbz$Eg4O4E2sSXO_0^!O1`Hpn##wEagS*|0IXew#WL+=B"
    "u`Ed;N@EmvH6Rjzi16%~C(=xio+k3DNF}ogH{L#{6XYF8Dd2m96pjd!j^hf_NV9|m3B)*ImJ+mh_ONq*ul}%FUp=wh!M~-hu0tH1"
    "lM00@%ER3#uq2%`o-siB1%2)E68zojJ|D;Z0P)_|o=rs(Y*W5lCI^#;DvHuj@LV|q)dOVCX@G7lg?B;1r?X8z-uVmi{bSU{fcdGL"
    "^Gj5O>W6}z>C5Wvnw`-$QbNTNWekE12#}({aRa$YGYBRCQyCT*s_rzto?<W0m)UR&us(!Y3OiB4#GP^~m;&Py6(#I?JJq!r=1lr#"
    ")#5ZVCun9b79&^Y2m0NO7!wVm0O-~?xZ?w(JSd5etQ^?qga8vTXRZOm2<;56SCLd%o)<ZQlA@X1GdqnUns1+18*fK_pMew1Lx?9J"
    "Vn$Zw&~YQtHz-7+62M6zC8cdkTEBa1knR5NV)_@q{N)#4Qu$N)8`Gqwo|r6!z#M>11MC0!Km6UF{+#^rPk;BH{|AlCWsUm9_5%JV"
    "66PSjcd%XZuL)lMpYYOH!cJBuaIs}Xp1uNOzd4P)&F8NG8Zyu4;ldc(9WsbuTD^G~8ouAC-ftj<B=UR|t^w$mYlw5)PX@&MzmH|Z"
    "dV8mS^`=eO9DF)Z*!hGaXwEiOinN0szwXW+)#G#Rq2B$EB9$0iT!_hGhg2d+e`Mk=_PZZn_U<fT!qM$W?0+6fn{W<Nl`)r;LXV8y"
    "@mp6|#k#^q3(X_n=QR#Ogi};FpVuMvRcy}GI}hRRJLiZB%nv_})D6XSqE+eWf!k5=uc|4Wyy^MPC^is2$U?jLosrlvw%WYk=pH`8"
    "LIl&kJ)!{_X5eGB`@%S<kzL)Dt(&t45Rg~TUSS8P?+f6{7?34+F}I+=nW2p4!Avy<{^$|Jo1Lo#d~5I>O(m7=!eVvsvAe!d&9Am+"
    "nf1RP=L5r6N4j)Kw1S}O`{U~FDr{qTqhO<i=d(PHz_7uAE!?#XEHwr8VLh=^Kg6+1fed|X8N}cgd15qox1n{9GnhG=*nww5(Cyud"
    "EG|(WE>~{&LqA_*;P?)<QoXYbhtDk%4UbR&s6i-Rx>G)AAYXmGjGXa>!)k9DwuI-&HLA5@c9};mE7+c&>hLb*jE(14vF8x{F+?Ix"
    "kQLAfM~r|sXS$0xQ91CuF1RW-Sy`q=x*9GKbq#DESD&})E7(O5_k1*pVu5M~I&-oFw#|96etOVdn1MfZ*`6bdVlP<DR;}$%J;M;q"
    "z^B1=Afr$;8;_E~_3rbV(@A2k;jRokJ5RG%&|sp#q26%Hm+tN1>fOUeRp~RFVI1l(DTQ({may6nPY*D}T3WU#I>CH9-hc^85MMh_"
    "6cH7!x;<5IE%!F2ENPVa%r=g#%LGe<y!ClSEbx=f>fHtIyUmwiK!s=PV5hQ3bQ(bv?4BC(8A~(p^VR$cniJzSpWrc64nQJeE%l~m"
    "DL;NjmcUCCtMKh01%Uw0P-aEyt|j$=_D)|{@2<MDm)$2%zbB3}G-hEC3qaJoRW8CQ^Yr^~$@Pp?I15<26jR4z1~|Dr6f95OGi#yw"
    "BCh)Mo%%BkchZsX(5g6s_&10ocflix_wBEB7B+59P>473ygRrmF3U1unNcl6-uyT^uCYZpw%mB_xQau-G+MfCcXZ>w`Q0Cqul)`O"
    "ZZ|E;q-5NEU*u;`rmBT)tUO(;;ZE`VB;e$ND9A36lGqr({)fN+M|j1dXN};37$S`{4_wx#vNL|3Ov0grt=W6NPNt1>&n|&$V+8@3"
    "N+a$jtk7RAf2<Z!S%i7khKm@&yIkik_T`PN6da1FIkcr=V<o_(;2j-plgJ+IxX^df;i@<*BT-0qd=YFTWlszE-_D!KYVkeJhi2Xl"
    "r{XM3P-WM7i$+q4>EJbH^cUXKy9hnYXHYyr2_u;s%?X;MTCXkOklYV%kO|;hdc)!jtYR9v=R7hbR(w7Se!rT#WBtDIfer)F7w0Ae"
    "`0sq21iL#|mvB;G#|e*F#gU-_&NWYT;`%kKpuXSRKF0aLhxh5B1LgB=JXQ%0BCQ=i6WT<{<5jq2GWg18A>b;M>EXJF3fH9*o_Ml{"
    "Oyj<bGu-FWIjW!=8I+|f)M8&Z8urCcn5kR*)YiKgEH^B+f_OJ|A6?N7>};IC0Vfz_JR1crg5w=1k-NhRaIJp(^&kHNyTfxpO&k`e"
    "-_;s0$|Le4Q}?kSV|>s05j02rolBIH?OoWp_0+=6*<E}R-u&MI&9ADCj_R4YdiSL*dwcd)fD=1So(RVC)>#vS_Y9b{TDrnxrF_Q%"
    "U|&#hSSnYVlNwyccHuqs?Gjf$LmKOZr8q#s4SHyId_t#x|EP0GpwH(4q8R5tDCts<BH8Fu0+zl(K@Ow68(YRDN8sy5Tf`+tX5iKn"
    "3R<*hTgfO^I?A$~wGgzOz54liJvCj;&-TW4P>@G@-JXn5NIOm3vluYz^)_$LP=X8WNL!nIxLAn!v`m>RJ3yPV{y2pZ#Pwu*!sWn("
    "L^1ddS-_rl@7uNu%}$^=#@x}(DLi%L+n;zP0Q8XOtaST!ggp>sM7ke7lJyk4A2(1B2A~iNzX`snz~@cl6yo(Dk6OE*df_07!(#0C"
    "9vXZ;*!ofqqSMaY1#C@kP>hM?RO&>Q33u(6wb(QD!?}8H2L8}{d6Bt^4Kqc;TrVHl(KL?^x?`WJ83+ji?%QDytCgkTg>j>5+kAKM"
    "8uI~5x9iCrzq=M;j68Q7CFEK@I?!7aI7AZm$kNORaIX-W84)HzmMup|9O<=dlv-Iot4^<RhkKzJPSw!}H44{jQ!eBBqC5R~1jt~q"
    "j&RJT`^0d@m|dzGHUSD??8B%1h6KEv$)qWxvgM$yg3;+QB05A2k@hA~B#V;>ka*zI@41ct;G^KFdMkK1d~hQM7nOyXlC3k{pbZEc"
    "tJxjcCY|g1unRF4*)+Hk_BzDfzx2IC(cqf{OmQ&X8X9I1!{@E;r`hWHLA7|;uF(&Ug^6J$a*?_rEvLJxk9VtQj}Wn(uMo!8zGw@s"
    "jloppp~&1r&%=Rc?E|vR!WUiQWic0Fh?B0|6Hkx*v)}(~@h4=^2E!vsT$=OSxJ(O=s_Rvp+v^4HQpbf!A#ibV6lIJ$>z9~HzW1K;"
    "1U?I>WE^Ets0!BFWTaJ%J)~d~&fXxR@cwcjX*61--3m9EnYC?#aAWkt+_xM$4i!UP+t$0J6hU|I8r)59<C~jvln5N!Db8r`-u?i7"
    "_~v?+G6;(MQ!@+&no?ba?k2S9We7x%FK;f70cU-8G2PpHTiu?9EeZb<kb&*d2z>SrnE~*ns>mEeplq^f8S`Us9^dY@`{xHQ8Y}k+"
    "_;en)aMfDQ?$uTG>;c93zAP6+#hgVV7p@v2w{wm=dyi|>+`DXxAP$|nQE?&DB9pDEhvi!@!)pfTNL$_q`nZlGWSJM*ePFV>^~)pF"
    "=6y1W#@?3#0;8LmGK_Q^Zrb6mm#`<n=+^7VSq^>s5(h<q%?(x5j)&=)sr!;9z3p4@h^2EjJUY}I|6m!pn=9{cPLWFD%b4PoamFAZ"
    "3ygGgKD343-W>pdz?bsT5Ch60ZDDz?iBJfh2>cQ3t?ufx`r~u>pR}vMB>Ubm$3Avh@-TBjJtdFoqn-Nw1vafe+=TOhV8C;fP)|zf"
    "EQN?FaNo6c6!a7?;3>54HOINgV3l$=5MmAHL$tZMO-@1!<x95!-c*28nMhh720#DR|NQ#5#sB)c0jm9gp5E;7JG5n{kF1+y==%){"
    "0VMPI!XQ>*83u6lTw_7V7JIMXU*In6e<5Wl>k}GAhUdb299djOh8JKU+~XJxAQH}se!h-bF6ldvQCyS|Feo?K5{e-rzz_CqxuE<L"
    "Hd-IQL!@zqX%L?&hYRCUCB`IC3sq8L0f2OG5)q#nyiOahj^ieKzYg$;ZrGRD;t(riuW2b*3kittSwoEd{4PesAuo-{RC}R?EtjI_"
    ">fe>IgR9<ssOC4pNZ|QazVMyLhO06$E-M3D2+{ucPmRCOfmcDOlB-<nR@7h_H9KR-4}LL+Ce8aWTEfF*X_Duz*P^?AK3gqpcbD$A"
    "RqO{Yi$e^n64=FVWrsD{{G0O?o9BbK;meOP5$Bl%H0fd&u0w0Y5yc*!!5UCaO89miTpMSwKqBO=Wu)zeS+d<JciTm_3~_qgn|NMb"
    "(Om_;WCrXxt^&i{+lmMzb{1y9w@~yH`66?;D$c;Q1T1xowB$C1S*SMNR`>1_0+8M~1tLxvr78(qv72-T_2NnhpG$<RVjM25LhkHH"
    "D~p2p8%$eipF@O8;-F-j2ks);JqxG)^a(}wzN9$pSQ$nfHQ8DoNe{Baq~5fJvyZ&aCe*PGqCjS@)U6rh#viX@-w`Gy;2wSXWx%fh"
    "wX|~c%R00Zwq{`e)X%Q5pyI2onYa)t$=mZCSW_pcmX_<suiN@*!(9t&R02fQsk1$l<$>K@#Z<}WD{DD?A)`XNOqwypleXnCO}Y3C"
    "11Fm?Gky;Z*hebE(x4T5Q91SIatUC6Z{<_{<_Vg4Z-O9DF-}7?tX(6FY_u_jh6<x$6M9R8Q4q7FEQ8F=6bgG}Z%&s0|J08+{Rdt^"
    "fFC7HxM#ywBF<OfSW)=y+uB%!P*IUGS38H>?Bd}LB618el<z0us+gB7!~svvXX$0tpO2_=v)B|PeP9vZRSxJ@NjHU0kPX|wa1MjD"
    "Z@$nB09#P1AV^v{H)`WTDDmRFTA4>f;DebVzAKr4gK{g!%2v<ti7$`4XoY+rL@U@~O5<c!*P2si;MoK8w;x`2=TOzj_sDQzY;>OI"
    "!VQ45mEJsE2dC}0R^|JGFo*%T1xYKBV+aCOQ?GHMA*`SS;>)7Lg>exul^ZvuVr(91`Qy#SY_)VsB^RF$MP(;b=)6@jC(+yL$$f~h"
    "tGzu8N25Lvp)BI_b=dPA<Z5bPVhfz3Nt6jiJL_OQ{aZZnZ(d;Wcmi{BkvDH)L~Jr4dD3Dh5%k-933d`|kBF;<FMq00mIrz3qGe_6"
    "@6Tf5W9@Eru!v<%e?k!UVHRdM)4mlfMGefnvs`U#P@39@3-Q8O8C4WAa7h8m3U0xTU#wJjX8c7wyedvu!c2=o5fT!|xs7oCmSzaY"
    "D;@Y!^a_ddI2bN+9b(v2R9>%D2jlREFwMsu!2vER(@7?Uo1U{tvYDI9`R+q7w7%jUTok8;WUO@QE|h|(SNE%}iR#50|9VMuYOwhe"
    "Ubb=~6kuL$BRvmME5T^H3CZwozJf@(e=>ZDVN~NbB9&>{(uJpG1b2t{@a-O%GM~r83jrTw@K4uUhg9vTPA0%@^dmzVd5a}HW=7*g"
    "hQK|RtSRQ&H2fJgJ$unD17nybfibPro3#peSF59=?%`^8X$$#F{jde@)xH{%x4g4~e^@E^=8xgpI2CCKA%h!%P#*W6x*xVMu{O*l"
    "*~f<8eYa>yg<=?z1@!+No?&fbZI3u16l69SfnxoMozB^j4X18SwniZZ*g_%)gj2XXLDPCy&lWoy2Y@8Wj(TA^TnPAvWm4w(fBctW"
    "Kwuf?pWu~Y6?*-uTEZO@dcy(};|Lg0WUZV5<w>x$=KePEUHaK{N+yvrepBt-8Q~M*s<>on8HhA!#hz%8ex3aJPk+I~+|NB2%7r5?"
    "IXbesDc<T-Wa2bKX%pohRKn|MVh*-!YSriM45nl<fHTr%pW9h&CwDQQGkw%q!sZ<2BUo@8Zxfj?a3$yAVa%XjQjcv`7kij7>61p9"
    "_jl1d*#@*oB|>jP&!{*JBtW&S^`>YN_OFxw{g*%g9=H1-P9)rXX9l1z?2CFA`<#5V3LQ&>Rpz`^@uuwgPm<r||7QEl8)3`F#&1o)"
    "A+=l0W9+1i1H~Y!)(%n$iC)xuy3kwwfMqhYEZ)o%N~YuJp)^R{JF;h&QU~yc(6ZqSZ0-xW;My4b9SjRvF3KX(N7d8}tR#XR-zEn@"
    "%1thncEdGcyX7C<#*Rzk%K0h+a23v;7iktnE>D7z`WLehb$6#9_coBI<V{ZSxGXbt?8*f?jb9~Y>$f)DE4)A_ikU7;Rk*ogMMV@i"
    "FYt%hV0FK9_6otRFI5E=U1xcQa@fvW<NXH1vv26scrz<_Sq#RBC4rlNwc{0#-37th`lp7Y_d{YBDx}F0Vt4nrQsn?%8bXrYT|Y|!"
    "CzEFe++pShZOZ7zi(P#)@aUeqhU)+vW;o!{jUgy_!W=n-e7i(}^=0-TaDoLd3l_8;Gex?`pW%%)F`Io8b|JvET`xO^zBM>t@IH`8"
    "&x_K8tpbmxqAPfrdh1E=?7Vu82+vErge&79=O{wtCc}xbQ}4a177xJ)ji_+LRWTUOGR=z?X_L~WzyAGizb^ms+pn!D=|_6>wL7bw"
    "eROS758SQfc5L_()=2gcQT7WBkxd~kyab%kcR60-5?mOwC@sRw6?{-Ov9`McXOWWn-q2X$2nz^WmAfNDBB50Cs}S-KJW)Q5BU}|r"
    "2}Y5*QF%x}u_;_%u3+BU2W<c)szmU-aFfN9I_tbWLITR>%m`+sj2R9hf>YQ!fbhxx`kSA9`2{A;{AVxD6BZ&Hv{jD|t>x&x``p-!"
    "rpQeRk@xFh%j(G;0*JyFsYq;sNQ~fx%MvvduHKw(VWdLd>gIIP@37#~I6}1%leO$28>B@#3mcuKV^}}0J!G-U0P1V*JeIK0*R%cJ"
    "{+sIlA!25q8xBltN}c0?mlnDu!2N8YTABwRWTQr3%!^mXQ3+u}p1Oon+2^Xh1P{{LKWht&4C90t)?P(XD^jPP)}bX{Td+=udyB*1"
    "3W7wZJZS}K4MV1Sf6^P<wXVQh@n9+zi6|4r+f+qqsm)-FF&{IqOst`iz>=IybZ0Mbt_U{^pJifk8ig4XZqy){eK=&XU}1TXmuFT9"
    "`uqmxOs*pT?(yabatvGxFfd7Z;3k4J4N|OMtk=ggv|7Fz3tSXO8ANQ{U2IJT3*GLAGc2+Y()Z;Tq9`^gSE)%|awAdn5YgYB#xB9f"
    "Na_*ZFiONp0k)Q@mVt_F39mcX;5lz;IEukRWF{$FWV7LfRxq=D=*2BjsJC?wwjDtbzbOFhC1shE#>HM1ft;LlwvW3Ht}LzGhX7#L"
    "B|1>8QDKtx*||HX)>PZD%xAz*F*=h`7?f_g&z7sO=J50YX@le@d_^d@FqRC(SK54Q%c|a9#9aB=A#E|C!$G)9p!8tAp8kw{$`jN("
    ")IM~E#q<o8DbL(Q60u{fA%nmAc(=EGjEoN-QV!xs^IV5*dIE9ux?`VUuVDrOJ6GfYG8;1dzxwhQKZnKi!8R<Gq=hVbVch-0ZF&pk"
    "I__-vBY3zd)~Z0UayJ}Pgh23h?>x5AzYik7RWYn#B6N$qqNvXZ{1m3jFJ^DfpJKt#`+2YgECnOeu9a9i@~3@pI{n@bA=I#PY~@ei"
    "^&VW?&Fx7@qw0cWSz+9aFmc4OJLmWk)9J8Y%O4Rlc-uO7Tx5yJ!bG=5-l=9-;K5@{MxX+iFGGyi#yD)z@XU3o763r7Jd&M=m&Dj1"
    "RO%KNN%RdQ+1_x_sABsj&R<p^7LW~sr77v9!=VmniKHPnIM776#NN!S1)@0#Z|VsX$2u{AY=xvYX}yJ+o@#EAs2=`~1I$_*m1Zi{"
    "Eqp;-?wix8o9iuP(>;Aacxss2FgB-2tn2R5Gk+opXCHD^1UcNEb1Es`#?Fp~ZE%zI=EjKhGD;wo5g1_U+B<ITFPJOL2sYuKmtli8"
    "7&R$V=BBZ1FWH;ZoAZ_Ga^HUf;H9LANuu0kk4Xw0tf|5{`56kw`r;Oe6IwL*9+W^He%z9Zt`@3$?*|3r$m@q?4DX+dGHn;K@$^D$"
    "VEY(Yzb&Pi&AfMvWESi&5WWrxqp%Vb$`;fXwmNaK*SWvlS$=FWi`Rhz*vpZOQn<4rjj{tt?ssS3`Yn;cuDTLTzsg%f`kb)$*#q+4"
    "-oP_J@-j=)yj8z4x*-}Mkq%xbe%x0WG1L^9g*kVzx*->g9gJto)w4}M2M;caGjL65>8g9kCZ)S~b25jD>9aedK_*-q%OucA-bytP"
    "`v*%SPCC$+3>QcMiWJ13VcE*u;G_Ta_y6*jKNh$CG5I59g$A8*5EVqW@Z32%?(JPbL{IHHN)1je<tr`aocak5ETh@i_5jz$f#3|s"
    "fV*oK+FcAszqf%SZM-dLVJwBt%g{xVlI$Tkp3eE5-o_$D7QVv=*TqOa<6$b?Rkv*UZQL|3H*Jc^_v+w6uxJ^}m76{mL=~vl_Ihi_"
    "_40l-|6~Nu7A}l=q!JmiHeH5UiwY1Oz25Mh6T+^pSGzNZ@aC(FQ=+GHU-XC<$0i3D%v_o{ry@iB?gOBl!KUKg`U>od4E6h3A7>Qy"
    "B8Beg=;q?YM!wz(CtMk4C0eGSRR*^imA6RHe|X2H{=C&f6ul{;f{S+KWzWU&O#NiCAuM>Uu?AZJ5RJD0plQ-MW2k`hWYQV~Z>JI}"
    "ut!R3h@9LOTPsg*>$6QsM0v58h*_p(u3QraPM2FphhhwrbR5Cq0Yn8mDs9F6#=7WtC-wC*#jD&`4nZ+JV*)THZqmi3j7}%3tqF|H"
    "?%nm1k5q(nRKkF@YSNLA1KJG4y0-De8!f_>F-PupVOlS(sfq#OLTiA$OK&0!rxu~kc~q(vgTQc`ZAZ|C9}d0MM8ji-^3Mfx8w7~6"
    "TRoo~<ac~{9=Xbq6vntVpcx5z`wgY(KM<JrA_s--bYaAcR)3Qn2Rrq;zB@sMcpuX^h~gYh7;AOIDI4pqpJMs7NpA;UUYv>ZFjq>n"
    "aI>Oqf=WLSqTR)Zwny9#T41+iT9tX?60B@f*~=r?Fz|6Qox*E)V_4@vr|vu~L5o%0eqSA+G7a6m@2BCq7(N=Xgt-I;9S)uK)&y*G"
    "vJat`dlAMd*cM^ZR%+AI2^Qxp@tsfx_qK#1pFo3wV1=72wxrO_4e;3z;9_@}&$7m)Mp4RE+YeFyAeOM9ZDZGbeKe>@$rHo4+v6ZD"
    "uj%2to3jTP+HP)-2tMJ$xC~_w6tczHC!B(buqB+!F`_FGFN*<c8cYehTfIqz!A|X5UyMksz*TV(r6$M{w=O^?5uz}NJs`&H+?({9"
    "M7S;nWESSbEcZYE-~R`8S<o2"
)



class Spider(BaseSpider):
    def __init__(self):
        self.classes = CLASSES
        self.host = HOST
        self.proxy = ""
        self.cookie = ""
        self.ua = UA
        self.pic_mode = "weserv"
        self._cache = {}   # path -> (ts, data)，列表/详情短缓存
        self._dead = {}    # host -> 失败时刻，冷却 180s 不再串行等
        self._last_err = ""  # 最近一次 API 失败原因，下钻失败诊断卡用
        self._channel = "fetch"  # 上次成功通道，403 救援后直连优先

    def getName(self):
        return "GetAV·1219e"

    def getDependence(self):
        return []

    def init(self, extend=""):
        try:
            ext = self._parse_extend(extend)
            h = ext.get("host") or ext.get("url") or ""
            if isinstance(h, str) and h.startswith("http"):
                self.host = h.rstrip("/")
            if ext.get("proxy"):
                self.proxy = str(ext["proxy"])
            if ext.get("cookie"):
                self.cookie = str(ext["cookie"])
            if ext.get("ua"):
                self.ua = str(ext["ua"])
            if ext.get("pic"):
                self.pic_mode = str(ext["pic"])
        except Exception as e:
            self.log("init " + type(e).__name__)

    def homeContent(self, filter=False):
        return {"class": self.classes, "filters": {}}

    def getHomeContent(self, filter=False):
        return self.homeContent(filter)

    def homeVideoContent(self):
        try:
            data = self._api("/api/movies?category=latest&limit=24&page=1&locale=zh")
            return {"list": self._cards((data or {}).get("movies") or [])}
        except Exception as e:
            self.log("homeVideo " + type(e).__name__)
            return {"list": []}

    def categoryContent(self, tid="latest", pg=1, filter=False, extend=None):
        try:
            ext = self._parse_extend(extend)
            page = self._page(pg)
            cat = unquote(str(tid or "latest")).strip()
            # 个别壳 folder 下钻把实体 id 塞 extend 而非 tid，一并认
            if cat in FOLDERS or cat == "latest":
                for v in (ext or {}).values():
                    k2, e2 = self._split_entity(v)
                    if k2 in ENTITY and e2:
                        cat = "%s:%s" % (k2, e2)
                        break
            if cat in FOLDERS:
                return self._folder_list(cat, page)
            kind, eid = self._split_entity(cat)
            if kind in ENTITY and eid:
                return self._entity_movies(kind, eid, page)
            sort = "&sortBy=views" if cat == "hot" else ""
            data = self._api("/api/movies?category=%s%s&limit=24&page=%d&locale=zh"
                             % (quote(cat, safe="-"), sort, page))
            if data is None:
                return self._diag_page(cat, page)
            items = self._cards(data.get("movies") or [])
            return {"list": items, "page": page,
                    "pagecount": self._int(data.get("totalPages"), page),
                    "limit": len(items),
                    "total": self._int(data.get("total"), 0)}
        except Exception as e:
            self.log("category " + type(e).__name__)
            self._last_err = type(e).__name__
            return self._diag_page(str(tid or "latest"), self._page(pg))

    def detailContent(self, ids=None):
        vod_id = self._norm_ids(ids)
        if not vod_id:
            return {"list": [self._skeleton("")]}
        try:
            # 不支持 folder 的壳会把女优/类型等卡当详情打开（vod_id 形如
            # star:1040）：给首 24 部选集兜底，点集走 playerContent 现取。
            kind, eid = self._split_entity(vod_id)
            if kind in ENTITY and eid:
                return {"list": [self._entity_detail(kind, eid)]}
            d = self._api("/api/movies/%s?locale=zh" % quote(vod_id, safe="-")) or {}
            if not d.get("id"):
                return {"list": [self._skeleton(vod_id)]}
            sources = self._sources(d)
            froms, urls = [], []
            for label, typ, _u in sources:
                froms.append(label)
                urls.append("正片$%s|%s" % (d["id"], typ))
            if not froms:
                froms, urls = ["自動"], ["正片$%s|" % d["id"]]
            stars = [(s.get("shareName") or s.get("name") or "")
                     if isinstance(s, dict) else str(s or "")
                     for s in (d.get("stars") or [])]
            vod = {
                "vod_id": d["id"],
                "vod_name": d.get("title") or d["id"],
                "vod_pic": self._pic(d),
                "vod_remarks": self._dur(d),
                "vod_content": d.get("description") or d.get("plot") or "",
                "vod_actor": ",".join([s for s in stars if s][:8]),
                "vod_director": ((d.get("director") or {}).get("name")
                                 if isinstance(d.get("director"), dict)
                                 else str(d.get("director") or "")),
                "vod_year": str(d.get("date") or "")[:4],
                "vod_area": "",
                "vod_type": ",".join([((g.get("name") or "")
                                       if isinstance(g, dict)
                                       else str(g or ""))
                                      for g in (d.get("genres") or [])][:6]),
                "vod_play_from": "$$$".join(froms),
                "vod_play_url": "$$$".join(urls),
            }
            return {"list": [vod]}
        except Exception as e:
            self.log("detail " + type(e).__name__)
            return {"list": [self._skeleton(vod_id)]}

    def searchContent(self, key="", quick=False, pg="1"):
        try:
            page = self._page(pg)
            data = self._api("/api/search?q=%s&locale=zh&page=%d&limit=24"
                             % (quote(str(key or "").strip()), page))
            if data is None:
                return {"list": [self._diag_card(
                    "latest", "搜索失败 %s 点此看最新"
                    % (self._last_err or "无数据"))],
                    "page": page, "pagecount": 1, "limit": 1, "total": 0}
            items = self._cards(data.get("movies") or [])
            return {"list": items, "page": page,
                    "pagecount": self._int(data.get("totalPages"), page),
                    "limit": len(items),
                    "total": self._int(data.get("total"), 0)}
        except Exception as e:
            self.log("search " + type(e).__name__)
            self._last_err = type(e).__name__
            return {"list": [self._diag_card(
                "latest", "搜索失败 %s 点此看最新" % type(e).__name__)],
                "page": 1, "pagecount": 1, "limit": 1, "total": 0}

    def playerContent(self, flag="", id="", vipFlags=None):
        try:
            pid = str(id or "")
            vid, _, typ = pid.partition("|")
            detail_url = "%s/zh/videos/%s" % (self.host, vid.lower())
            d = self._api("/api/movies/%s?locale=zh" % quote(vid, safe="-"),
                          ttl=45) or {}
            sources = self._sources(d)
            url = ""
            for _label, t, u in sources:
                if t == typ:
                    url = u
                    break
            if not url and sources:
                url = sources[0][2]
            if url:
                proxy_base = ""
                try:
                    proxy_base = str(self.getProxyUrl() or "")
                except Exception:
                    proxy_base = ""
                if proxy_base:
                    sep = "&" if "?" in proxy_base else "?"
                    play = "%s%surl=%s#.m3u8" % (proxy_base, sep, quote(url, safe=""))
                else:
                    play = url
                return {"parse": 0, "url": play, "format": "m3u8",
                        "header": {"User-Agent": self.ua, "Referer": detail_url}}
            return {"parse": 1, "url": detail_url,
                    "header": {"User-Agent": self.ua, "Referer": self.host + "/zh"}}
        except Exception as e:
            self.log("player " + type(e).__name__)
            return {"parse": 1, "url": self.host + "/zh",
                    "header": {"User-Agent": self.ua}}

    def liveContent(self, url=""):
        return []

    def localProxy(self, param=None):
        try:
            if isinstance(param, (bytes, bytearray)):
                param = param.decode("utf-8", "ignore")
            if isinstance(param, str):
                from urllib.parse import parse_qsl
                p = dict(parse_qsl(param.lstrip("?")))
            else:
                p = param if isinstance(param, dict) else {}
            url = unquote(str(p.get("url") or ""))
            if not url.startswith("http"):
                return [404, "text/plain", "invalid url"]
            if str(p.get("do") or "") == "img":
                data, ctype = self._get_bytes(url)
                if not data:
                    return [502, "text/plain", "upstream image unavailable"]
                return [200, ctype or "image/jpeg", data]
            text = self._get_text(url, referer=self.host + "/zh")
            if not text or "#EXTM3U" not in text[:64]:
                return [502, "text/plain", "upstream playlist unavailable"]
            return [200, "application/vnd.apple.mpegurl",
                    self._rewrite_playlist(text, url)]
        except Exception as e:
            self.log("localProxy " + type(e).__name__)
            return [502, "text/plain", "proxy error"]

    def isVideoFormat(self, url=""):
        return bool(re.search(r"\.(m3u8|mp4)(\?|#|$)|index\.txt(\?|$)",
                              str(url or ""), re.I))

    def manualVideoCheck(self):
        return False

    def action(self, action=""):
        return ""

    def destroy(self):
        pass

    # ---------- helpers ----------
    def _page(self, pg):
        try:
            page = int(float(pg))
        except Exception:
            return 1
        return page if page > 0 else 1

    def _int(self, v, default=0):
        try:
            return int(float(v))
        except Exception:
            return default

    def _diag_card(self, tid, name):
        # 诊断卡：失败别给空白，原因全写 vod_name（remarks 壳里截断），
        # folder 形态点卡以 type_id 重试同一入口。
        return {"vod_id": tid, "type_id": tid, "vod_tag": "folder",
                "vod_name": name, "vod_pic": "",
                "vod_remarks": self._last_err or "无数据"}

    def _diag_page(self, tid, page):
        card = self._diag_card(
            tid, "失败 %s %s 点此重试"
            % (tid, self._last_err or "无数据"))
        return {"list": [card], "page": page, "pagecount": page,
                "limit": 1, "total": 0}

    def _headers(self, referer=None):
        h = {"User-Agent": self.ua, "Referer": referer or (self.host + "/zh"),
             "Accept": "application/json, text/plain, */*"}  # 不手动设
        # Accept-Encoding：okhttp 手动设了就不自动解压，gzip 正文变乱码
        # JSON 解析失败整类空白（2026-12-19 实机类型/片商/系列/番号
        # 加载不出，速度版加 gzip 后出现）；不设则 okhttp 自动 gzip+解压
        if self.cookie:
            h["Cookie"] = self.cookie
        return h

    def _fetch_text(self, url, timeout, referer=None):
        # host fetch 返回形态各壳不一（2026-12-19 模拟复现：只有
        # .text 形态能过，content bytes/str/dict、status 属性、dict
        # 响应、裸 str/bytes 全被旧版吞成空）。全形态兼容：
        target = (self.proxy + quote(url, safe="")) if self.proxy else url
        r = self.fetch(target, headers=self._headers(referer), timeout=timeout)
        if r is None:
            self._last_err = "fetch返回None"
            return ""
        if isinstance(r, (str, bytes, bytearray)):
            return self._body_text(r)
        if isinstance(r, dict):
            status = None
            for k in ("status_code", "status", "code"):
                if r.get(k) is not None:
                    status = r[k]
                    break
            if status is None:
                status = 200
            body = None
            for k in ("content", "text", "data", "body"):
                if r.get(k) is not None:
                    body = r[k]
                    break
        else:
            status = None
            for attr in ("status_code", "status", "code"):
                v = getattr(r, attr, None)
                if v is not None:
                    status = v
                    break
            if status is None:
                status = 200
            body = getattr(r, "content", None)
            if body is None:
                try:
                    body = r.text
                except Exception:
                    body = None
        try:
            status = int(status)
        except Exception:
            status = 0
        if status != 200:
            self._last_err = "HTTP%s" % status
            return ""
        text = self._body_text(body)
        if not text:
            # content 空但 text 有的壳再兜一层
            try:
                text = self._body_text(r.text if not isinstance(r, dict)
                                       else r.get("text"))
            except Exception:
                text = ""
        if not text:
            self._last_err = "响应体空(%s)" % type(r).__name__
        return text

    def _body_text(self, body):
        if body is None:
            return ""
        if isinstance(body, (dict, list)):
            try:
                return json.dumps(body, ensure_ascii=False)
            except Exception:
                return ""
        if isinstance(body, (bytes, bytearray)):
            raw = bytes(body)
            if raw[:2] == b"\x1f\x8b":
                try:
                    import gzip
                    return gzip.decompress(raw).decode("utf-8", "ignore")
                except Exception:
                    return ""
            return raw.decode("utf-8", "ignore")
        return str(body)

    def _split_entity(self, s):
        # folder 下钻 tid 形态各壳不一：genre:1 / genres:1 / genre/1 /
        # URL 编码后形态都认，统一成单数前缀。
        s = unquote(str(s or "")).strip()
        m = re.match(r"^(stars?|genres?|studios?|series|codes?)[:/](.+)$", s)
        if not m:
            return "", ""
        kind = {"stars": "star", "genres": "genre", "studios": "studio",
                "codes": "code"}.get(m.group(1), m.group(1))
        return kind, m.group(2).strip()

    def _urllib_text(self, url, timeout, referer=None):
        # urllib 直连兜底：API 拦 okhttp UA（403），壳 fetch 若不认
        # 源给的移动 UA/头就整类失败（2026-12-19 片商下钻实机）。
        # Chaquopy 内 urllib 可用，主线程串行不碰宿主 fetch。
        import urllib.request
        import urllib.error
        target = (self.proxy + quote(url, safe="")) if self.proxy else url
        req = urllib.request.Request(target, headers=self._headers(referer))
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
                if r.status != 200:
                    self._last_err = "直连HTTP%s" % r.status
                    return ""
                return self._body_text(raw)
        except urllib.error.HTTPError as e:
            self._last_err = "直连HTTP%s" % e.code
            return ""
        except Exception as e:
            self._last_err = "直连" + type(e).__name__
            return ""

    def _api(self, path, ttl=120):
        # 主线程串行（并行竞速 Chaquopy 子线程 host fetch 疑失效，
        # 已弃）。双通道：先宿主 fetch 全镜像，再 urllib 直连全镜像；
        # 单镜 4 秒、总预算 18 秒（双通道），_last_err 记每镜像结果
        # 供诊断卡全显。首选上次成功镜像。
        now = time.time()
        hit = self._cache.get(path)
        if hit and now - hit[0] < ttl:
            return hit[1]
        hosts = [self.host] + [h for h in CANDIDATES if h != self.host]
        deadline = now + BUDGET
        errs = []
        channels = (("urllib", "fetch") if self._channel == "urllib"
                    else ("fetch", "urllib"))
        for channel in channels:
            for host in hosts:
                left = deadline - time.time()
                if left <= 0.5:
                    break
                tag = host.split("//")[-1].split(".")[-1]
                try:
                    if channel == "fetch":
                        text = self._fetch_text(
                            host + path,
                            timeout=max(1, min(4, int(left))),
                            referer=host + "/zh")
                    else:
                        text = self._urllib_text(
                            host + path,
                            timeout=max(1, min(4, int(left))),
                            referer=host + "/zh")
                    if not text or "Attention Required" in text[:2000]:
                        errs.append("%s:%s" % (tag, "CF页" if text
                                               else (self._last_err or "空")))
                        continue
                    data = json.loads(text)
                    if isinstance(data, dict) and data.get("success") \
                            and isinstance(data.get("data"), dict):
                        self.host = host
                        self._channel = channel
                        self._last_err = ""
                        self._dead.pop(host, None)
                        if len(self._cache) > 60:
                            self._cache.clear()
                        self._cache[path] = (time.time(), data["data"])
                        return data["data"]
                    errs.append("%s:success=%s" % (
                        tag, data.get("success") if isinstance(data, dict)
                        else type(data).__name__))
                except Exception as e:
                    self.log("api " + type(e).__name__)
                    errs.append("%s:%s" % (tag, type(e).__name__))
            if time.time() >= deadline:
                break
        self._last_err = ";".join(errs) or "无镜像可用"
        return hit[1] if hit else None  # 全失败回旧缓存，好过空白

    def _get_text(self, url, referer=None):
        try:
            first, second = ((self._urllib_text, self._fetch_text)
                             if self._channel == "urllib"
                             else (self._fetch_text, self._urllib_text))
            text = first(url, timeout=8, referer=referer)
            if text:
                return text
            return second(url, timeout=8, referer=referer)
        except Exception as e:
            self.log("get " + type(e).__name__)
            return ""

    def _get_bytes(self, url):
        # 封面 CDN 拦 okhttp UA（壳图片加载器默认 UA，实测 403），
        # 浏览器 UA 200。经 localProxy 带浏览器 UA 取图回壳。
        try:
            import urllib.request
            req = urllib.request.Request(url, headers={
                "User-Agent": self.ua, "Referer": self.host + "/zh",
                "Accept": "image/avif,image/webp,image/*,*/*;q=0.8"})
            with urllib.request.urlopen(req, timeout=15) as r:
                return r.read(), r.headers.get_content_type()
        except Exception as e:
            self.log("img " + type(e).__name__)
            return b"", ""

    def _pic(self, m):
        if not isinstance(m, dict):
            return ""
        img = m.get("localImg") or m.get("img") or m.get("posterUrl") or ""
        if not isinstance(img, str):
            img = str(img)
        if not img:
            return ""
        raw = img if img.startswith("http") else STATIC + (
            img if img.startswith("/") else "/" + img)
        # 封面 CDN 拦 okhttp/无 UA，localProxy 图版实机无图。改 weserv
        # 中转普通 https 图（okhttp 实测 200）；ext pic=direct 切直连+@头。
        if self.pic_mode == "direct":
            return "%s@User-Agent=%s@Referer=%s/zh" % (
                raw, quote(self.ua), self.host)
        # 缩到 360 宽 webp：原图 213KB -> 约 30KB，一页 24 张省九成流量
        return ("https://images.weserv.nl/?url="
                + quote("ssl:" + raw.split("://", 1)[-1], safe="")
                + "&w=360&output=webp&q=80")

    def _static_rows(self, cat):
        if not hasattr(self, "_static"):
            try:
                self._static = json.loads(zlib.decompress(
                    base64.b85decode(_STATIC_B85)).decode("utf-8"))
            except Exception as e:
                self.log("static " + type(e).__name__)
                self._static = {}
        return self._static.get(cat) or []

    def _folder_list(self, cat, page):
        path, key, prefix = FOLDERS[cat]
        rows = self._static_rows(cat)
        truncated = cat in ("series", "stars")
        # 静态索引覆盖到的满页零网络出（类型/片商/番号全量，系列/女优
        # 前 300 即前 12 满页）；截断类的静态尾页（第 13 页只有 12 张）
        # 必须走网络出满页，否则翻 p14 跳过 12 个实体（1219e 深验）。
        # 全量类的尾页是真尾页，静态出即可。
        static_full = rows and page * 24 <= len(rows)
        static_tail = rows and (page - 1) * 24 < len(rows)
        if static_full or (static_tail and not truncated):
            items = []
            for eid, name, count, pic in rows[(page - 1) * 24: page * 24]:
                # folder 卡必须带 type_id：壳以 type_id 作 tid 调
                # categoryContent 下钻（MissAV 实机形态），只给 vod_id
                # 的壳会传错 tid 致下钻暂无数据（2026-12-19 实机）
                items.append({"vod_id": "%s:%s" % (prefix, eid),
                              "type_id": "%s:%s" % (prefix, eid),
                              "vod_name": name or eid,
                              "vod_pic": self._pic({"localImg": pic}) if pic else "",
                              "vod_remarks": ("%s部" % count) if count else "",
                              "vod_tag": "folder"})
            total_pages = (len(rows) + 23) // 24
            if truncated:
                total_pages = max(total_pages, page + 1)  # 索引外还有，容翻页走网络
            return {"list": items, "page": page, "pagecount": total_pages,
                    "limit": len(items),
                    # 截断类静态 300 不是总数，不造假 total
                    "total": 0 if truncated else len(rows)}
        data = self._api("%s?locale=zh&limit=24&page=%d" % (path, page), ttl=1800)
        if data is None:
            if static_tail:
                # 网络失败回静态尾页（12 张也好过空白/诊断）
                items = [{"vod_id": "%s:%s" % (prefix, eid),
                          "type_id": "%s:%s" % (prefix, eid),
                          "vod_name": name or eid,
                          "vod_pic": self._pic({"localImg": pic}) if pic else "",
                          "vod_remarks": ("%s部" % count) if count else "",
                          "vod_tag": "folder"}
                         for eid, name, count, pic
                         in rows[(page - 1) * 24: page * 24]]
                return {"list": items, "page": page,
                        "pagecount": page + 1, "limit": len(items),
                        "total": 0}
            return self._diag_page(cat, page)
        items = []
        for e in (data.get(key) or []):
            if not isinstance(e, dict):
                continue
            eid = str(e.get("id") or "")
            if not eid:
                continue
            pic = ""
            avatar = e.get("localAvatar") or e.get("avatar") or ""
            if avatar:
                pic = self._pic({"localImg": avatar})
            elif e.get("recentMovies"):
                pic = self._pic(e["recentMovies"][0])
            count = e.get("movieCount")
            items.append({"vod_id": "%s:%s" % (prefix, eid),
                          "type_id": "%s:%s" % (prefix, eid),
                          "vod_name": e.get("name") or eid,
                          "vod_pic": pic,
                          "vod_remarks": ("%s部" % count) if count else "",
                          "vod_tag": "folder"})
        pag = data.get("pagination")
        pag = pag if isinstance(pag, dict) else {}
        return {"list": items, "page": page,
                "pagecount": self._int(pag.get("totalPages")
                                       or data.get("totalPages"), page),
                "limit": len(items),
                "total": self._int(pag.get("total") or data.get("total"), 0)}

    def _entity_detail(self, kind, eid):
        data = self._api("%s/%s?locale=zh&limit=24&page=1"
                         % (ENTITY[kind], quote(eid, safe="-"))) or {}
        movies = [m for m in (data.get("movies") or [])
                  if isinstance(m, dict)]
        eps = ["%s$%s|" % (m["id"], m["id"]) for m in movies if m.get("id")]
        pic = ""
        avatar = data.get("localAvatar") or data.get("avatar") or ""
        if avatar:
            pic = self._pic({"localImg": avatar})
        elif movies:
            pic = self._pic(movies[0])
        pag = data.get("pagination")
        total = ((pag.get("total") if isinstance(pag, dict) else None)
                 or data.get("movieCount") or len(eps))
        name = data.get("name") or eid
        if not eps:
            name = "失败 %s:%s %s" % (kind, eid,
                                      self._last_err or "无数据")
        return {"vod_id": "%s:%s" % (kind, eid),
                "vod_name": name,
                "vod_pic": pic,
                "vod_remarks": "%s部" % total,
                "vod_content": data.get("description") or "",
                "vod_actor": "", "vod_director": "", "vod_year": "",
                "vod_area": "", "vod_type": "",
                "vod_play_from": "作品",
                "vod_play_url": "#".join(eps) if eps
                else "正片$%s:%s|" % (kind, eid)}

    def _entity_movies(self, kind, eid, page):
        data = self._api("%s/%s?locale=zh&limit=24&page=%d"
                         % (ENTITY[kind], quote(eid, safe="-"), page))
        if data is None:
            # 诊断卡：下钻失败别给空白（任何页），原因全写 vod_name
            # （remarks 在壳里被截断看不到），点卡重试下钻
            return self._diag_page("%s:%s" % (kind, eid), page)
        items = self._cards(data.get("movies") or [])
        pag = data.get("pagination")
        pag = pag if isinstance(pag, dict) else {}
        if not items and page == 1:
            self._last_err = "接口无作品"
            return self._diag_page("%s:%s" % (kind, eid), page)
        return {"list": items, "page": page,
                "pagecount": self._int(pag.get("totalPages"), page),
                "limit": len(items),
                "total": self._int(pag.get("total"), 0)}

    def _dur(self, m):
        sec = m.get("durationSeconds") or m.get("videoLength") or 0
        try:
            sec = int(sec)
        except Exception:
            sec = 0
        if sec <= 0:
            return ""
        return "%d:%02d:%02d" % (sec // 3600, sec % 3600 // 60, sec % 60)

    def _cards(self, movies):
        items, seen = [], set()
        for m in movies:
            if not isinstance(m, dict):
                continue
            vid = str(m.get("id") or "")
            if not vid or vid in seen:
                continue
            seen.add(vid)
            items.append({"vod_id": vid,
                          "vod_name": str(m.get("title") or vid),
                          "vod_pic": self._pic(m),
                          "vod_remarks": self._dur(m)})
        return items

    def _sources(self, d):
        raw = []
        for s in (d.get("videoSources") or []):
            if not isinstance(s, dict):
                continue
            typ = str(s.get("type") or "")
            url = str(s.get("url") or "")
            if not typ or not url.startswith("http"):
                continue
            try:
                pri = int(s.get("priority") or 0)
            except Exception:
                pri = 0
            raw.append((pri, typ, url))
        def q(typ):
            m = re.search(r"_(\d+)p$", typ, re.I)
            if m:
                return int(m.group(1))
            return 2160 if typ.lower().endswith("_4k") else 0
        raw.sort(key=lambda x: (-x[0], -q(x[1])))
        out, seen = [], set()
        for _pri, typ, url in raw:
            label = self._label(typ)
            if label in seen:
                continue
            seen.add(label)
            out.append((label, typ, url))
        return out

    def _label(self, typ):
        m = re.match(r"(.+?)_(\d+p|4k)$", typ, re.I)
        if not m:
            return typ
        kind = {"raw": "原版", "uc": "无码", "uc-uc": "无码", "uc-u": "无码",
                "uc-ltx": "无码字幕", "cn": "字幕", "uc-cn": "无码字幕"}.get(
                    m.group(1).lower(), m.group(1))
        return "%s %s" % (kind, m.group(2).upper().replace("4K", "4K"))

    def _rewrite_playlist(self, text, base_url):
        out = []
        for raw in text.replace("\r", "").split("\n"):
            line = raw.strip()
            if not line:
                continue
            if line.startswith("#"):
                if 'URI="' in line:
                    line = re.sub(r'URI="([^"]+)"',
                                  lambda m: 'URI="%s"' % urljoin(base_url, m.group(1)),
                                  line)
                out.append(line)
            else:
                out.append(urljoin(base_url, line))
        return "\n".join(out) + "\n"

    def _skeleton(self, vid):
        return {"vod_id": vid, "vod_name": vid or "暂无数据",
                "vod_pic": "", "vod_remarks": "",
                "vod_content": "", "vod_actor": "", "vod_director": "",
                "vod_year": "", "vod_area": "", "vod_type": "",
                "vod_play_from": "自動", "vod_play_url": "正片$%s|" % vid}

    def _norm_ids(self, ids):
        if isinstance(ids, dict):
            ids = ids.get("vod_id") or ids.get("id") or ""
        if isinstance(ids, (list, tuple)):
            ids = ids[0] if ids else ""
        if isinstance(ids, (bytes, bytearray)):
            ids = ids.decode("utf-8", "ignore")
        return str(ids or "").strip()

    def _parse_extend(self, extend):
        if isinstance(extend, dict):
            return extend
        if isinstance(extend, (bytes, bytearray)):
            extend = extend.decode("utf-8", "ignore")
        if not isinstance(extend, str) or not extend.strip():
            return {}
        s = extend.strip()
        if s.startswith("{"):
            try:
                v = json.loads(s)
                return v if isinstance(v, dict) else {}
            except Exception:
                s = s.strip("{}")
        out = {}
        for part in re.split(r"[&,]", s):
            if "=" in part:
                k, v = part.split("=", 1)
                out[k.strip()] = unquote(v.strip().strip("'\""))
        return out
