import json, re, sys, requests, hashlib, base64
from urllib.parse import quote, unquote
sys.path.append('..')
from base.spider import Spider

class Spider(Spider):
    def init(self, e=""):
        self.h = "https://t.me"
        self.pa = "http://127.0.0.1:6080"
        self.c = {}
        self.chns = []
        self.s = requests.Session()
        self.s.headers = {'User-Agent': 'Mozilla/5.0'}
        self.up = False
        
        if not e: return
        
        d = self.s.get(e).json()
        if isinstance(d, dict):
            self.pa = d.get('pan_api', self.pa)
            if px := d.get('proxy'):
                self.s.proxies = {'http': px, 'https': px}
                self.up = True
            self.chns = d.get('channels', d.get('class', []))
        elif isinstance(d, list):
            self.chns = d
    
    def getName(self):
        return "TG频道"
    
    def homeContent(self, _):
        return {
            'class': [{
                "type_name": ch.get('type_name', ch.get('name', '')),
                "type_id": ch.get('type_id', ch.get('id', ''))
            } for ch in self.chns if isinstance(ch, dict)],
            'filters': {}
        }

    def _get_lt(self, u):
        pts = {
            '百度': r'pan\.baidu\.com',
            '夸克': r'pan\.quark\.cn',
            '阿里': r'www\.aliyundrive\.com|www\.alipan\.com',
            '移动': r'yun\.139\.com|caiyun\.139\.com',
            '天翼': r'cloud\.189\.cn',
            '115': r'www\.115\.com|115cdn\.com',
            'UC': r'pan\.uc\.cn|drive\.uc\.cn',
            '123': r'123pan\.(?:com|cn)|123(?:684|865|912|592)\.com',
            '磁力': r'^magnet:\?xt=urn:btih:'
        }
        for n, p in pts.items():
            if re.search(p, u, re.I):
                return n

    def _chk_ls(self, ls):
        if not ls: return set()
        
        ms = [li for li in ls if self._get_lt(li) == '磁力']
        os = [li for li in ls if self._get_lt(li) != '磁力']
        
        v = set(ms)
        if os:
            try:
                r = self.s.post(
                    f"{self.pa}/api/v1/links/check",
                    json={"links": list(set(os))},
                    timeout=5
                )
                d = r.json()
                v.update(d.get('valid_links', []))
                v.update(d.get('pending_links', []))
            except:
                v.update(os)
        return v

    def _img2b64(self, u):
        try:
            r = self.s.get(u, timeout=5)
            if r.status_code == 200:
                ct = r.headers.get('Content-Type', 'image/jpeg')
                pd = base64.b64encode(r.content).decode('utf-8')
                return f"data:{ct};base64,{pd}"
        except:
            pass
        return u

    def _p_tg_htm(self, htm):
        vl = []
        blks = htm.split('tgme_widget_message_bubble')[1:]
        
        for blk in blks:
            vs = re.findall(r'<video[^>]*?src=["\']([^"\']+\.mp4[^"\']*)["\']', blk, re.S)
            hs = re.findall(r'href=["\']?(https?://[^"\'\s>]+)', blk)
            ms = re.findall(r'magnet:\?xt=urn:btih:[a-zA-Z0-9]{32,40}', blk, re.I)
            
            ls = list(set([li for li in hs + ms if self._get_lt(li)]))
            if not vs and not ls:
                continue

            tm = re.search(r'js-message_?text[^>]*?>(.*?)</div>', blk, re.S)
            if tm:
                t = re.sub(r'<[^>]+>', '', tm.group(1)).strip()
                ls_ = [l.strip() for l in t.split('\n') if l.strip()]
                ttl = ls_[0] if ls_ else "TG资源"
            else:
                bs = re.findall(r'<b[^>]*?>(.*?)</b>', blk, re.S)
                ttl = "".join([re.sub(r'<[^>]+>', '', b).strip() for b in bs])
                ttl = ttl if len(ttl) >= 2 else "TG资源"

            ttl = re.sub(r'^(名称：|资源标题：)', '', ttl).strip()
            ttl = re.sub(r'(全\s*\d+集|共\s*\d+集|\d+集全|更新至\d+集|剧情|加更|更新).*$', '', ttl).strip()
            ttl = ttl[:100] + "..." if len(ttl) > 100 else ttl
            pm = re.search(r'background-image:url\([\'"]?(.*?)[\'"]?\)', blk)
            p = pm.group(1) if pm else "https://api.xinac.net/icon/?url=https://t.me"

            if self.up and p.startswith('http'):
                p = self._img2b64(p)
            
            vl.append({
                'title': ttl,
                'pic': p,
                'vids': vs[:3],
                'links': ls
            })

        all_ls = [li for v in vl for li in v['links']]
        v_ls = self._chk_ls(all_ls)
        
        res = []
        for v in vl:
            pfs, pus = [], []
            
            if v['vids']:
                pfs.append("直连")
                pus.append("#".join([f"视频{i+1}${u}" for i, u in enumerate(v['vids'])]))
            
            als = [li for li in v['links'][:5] if li in v_ls]
            for li in als:
                if (lt := self._get_lt(li)) == '磁力':
                    pus.append(li)
                else:
                    pus.append(f"一键推送$push://{li.replace('#', '%23')}")
                pfs.append(lt)
            
            if not pus:
                continue
            
            uid = hashlib.md5((v['title'] + str(v['vids']) + str(v['links'])).encode()).hexdigest()
            res.append({
                "vod_name": v['title'],
                "vod_id": json.dumps({
                    "id": uid,
                    "n": v['title'],
                    "p": v['pic'],
                    "f": "$$$".join(pfs),
                    "u": "$$$".join(pus)
                }),
                "vod_pic": v['pic'],
                "vod_remarks": " | ".join(pfs[:3])
            })
        return res
    
    def categoryContent(self, t_id, p_g, f, e):
        p_g = int(p_g)
        if p_g == 1:
            u = f"{self.h}/s/{t_id}"
        else:
            ck = f"{t_id}_{p_g}"
            if ck not in self.c:
                return {'list': []}
            u = f"{self.h}/s/{t_id}?before={self.c[ck]}"
        
        htm = self.s.get(u).text
        if m := re.search(r'before=(\d+)', htm):
            self.c[f"{t_id}_{p_g+1}"] = m.group(1)
        
        return {'list': self._p_tg_htm(htm)[::-1], 'page': p_g, 'pagecount': p_g + 1}
    
    def detailContent(self, ids_):
        d = json.loads(ids_[0])
        p = d['p']
        
        return {'list': [{
            "vod_name": d['n'],
            "vod_pic": p,
            "vod_play_from": d['f'],
            "vod_play_url": d['u'],
            "vod_content": d['n']
        }]}
    
    def playerContent(self, _f, id, _v):
        if id.startswith('一键推送$push://'):
            u = id.split('一键推送$push://')[1].replace('%23', '#')
        elif '$' in id:
            u = id.split('$')[-1]
        else:
            u = id
        
        h = {'User-Agent': 'Mozilla/5.0'}
        ps = 0
        
        return {
            'parse': ps,
            'url': u,
            'header': h,
            'proxy': self.s.proxies.get('http') if u.startswith('http') and ('video' in u.lower() or u.endswith('.mp4')) else None
        }
    
    def searchContent(self, k, q, pg_="1"):
        res = []
        for ch in self.chns:
            if cid := ch.get('id', ch.get('type_id')):
                u = f"{self.h}/s/{cid}?q={quote(k)}"
                res.extend(self._p_tg_htm(self.s.get(u).text))
                if len(res) > 20:
                    break
        return {'list': res}
