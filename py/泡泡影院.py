import sys
import re
import json
from urllib.parse import urljoin, quote

sys.path.append('..')
try:
    from base.spider import Spider as BaseSpider
except ImportError:
    class BaseSpider:
        def fetch(self, url, headers=None, **kw):
            import requests as rq
            kw.pop('timeout', None)
            r = rq.get(url, headers=headers or {'User-Agent': UA, 'Accept-Encoding': 'gzip, deflate'}, timeout=10, **kw)
            r.encoding = 'utf-8'
            return r

HOST = "https://www.jdzsm.cn"
UA = "Mozilla/5.0"

CATEGORIES = {
    "1": "电影", "2": "电视剧", "3": "综艺片", "4": "动漫",
    "24": "短剧", "6": "动作片", "7": "喜剧片", "8": "爱情片",
    "9": "科幻片", "10": "剧情片", "11": "战争片", "41": "动画片",
    "39": "恐怖片", "12": "记录片", "13": "国产剧", "14": "香港剧",
    "15": "韩国剧", "16": "欧美剧", "22": "台湾剧", "21": "日本剧",
    "20": "泰国剧", "23": "海外剧", "25": "大陆综艺", "45": "Netflix频道",
}


class Spider(BaseSpider):

    def init(self, extend=""):
        global HOST
        if extend and extend.startswith('http'):
            HOST = extend.rstrip('/')

    def homeContent(self, filter=False):
        r = {"class": [], "list": []}
        for k, v in CATEGORIES.items():
            r["class"].append({"type_id": k, "type_name": v})
        try:
            r["list"] = self._parse_items(self._fetch_page(HOST))[:30]
        except Exception:
            r["list"] = []
        return r
    def getName(self):
        return "泡泡影院"
    def isVideoFormat(self, url):
        return bool(url) and ('.m3u8' in str(url).lower() or '.mp4' in str(url).lower())
    def manualVideoCheck(self):
        return False

    def homeVideoContent(self):
        try:
            h = self._fetch_page(HOST)
            return {"list": self._parse_items(h)}
        except:
            return {"list": []}

    def categoryContent(self, tid, pg=1, filter=False, extend=""):
        pn = 1
        try:
            pn = max(int(str(pg)), 1)
        except:
            pass
        try:
            url = f"{HOST}/cast/{tid}" + (f"-{pn}.html" if pn > 1 else ".html")
            h = self._fetch_page(url)
            items = self._parse_items(h)
            return {
                "page": pn,
                "pagecount": self._pagecount(h, pn),
                "limit": 30,
                "total": len(items),
                "list": items,
            }
        except:
            return {"page": pn, "pagecount": 1, "limit": 30, "total": 0, "list": []}

    def detailContent(self, ids):
        if isinstance(ids, list):
            vid = ids[0] if ids else ""
        else:
            vid = str(ids) if ids else ""
        m = re.search(r'(\d+)', str(vid))
        vid = m.group(1) if m else ""
        if not vid:
            return {"list": []}
        try:
            h = self._fetch_page(f"{HOST}/drama/{vid}.html")
        except:
            return {"list": []}

        d = {
            "vod_id": vid, "vod_name": "", "vod_pic": "", "vod_year": "",
            "vod_area": "", "vod_class": "", "vod_director": "", "vod_actor": "",
            "vod_content": "", "vod_remarks": "", "vod_play_from": "", "vod_play_url": "",
        }

        tn = re.search(r'<title>(.*?)</title>', h)
        if tn:
            raw = tn.group(1).strip()
            nm = re.search(r'[《](.+?)[》]', raw)
            d["vod_name"] = nm.group(1) if nm else re.sub(r"(给我免费播放.*|免费播放.*|高清在线观看.*|在线观看.*)$", "", raw.split("_")[0].split("-")[0].strip())[:50]

        cover = re.search(r'myui-vodlist__thumb[^>]*background:\s*url\(([^)]+)\)', h)
        if not cover:
            cover = re.search(r'data-src="(https?://[^"]+\.(?:jpg|jpeg|png|webp))"', h, re.I)
        if cover:
            d["vod_pic"] = cover.group(1).strip()

        dm = re.search(r'name="description"\s+content="([^"]*)"', h)
        if dm:
            d["vod_content"] = dm.group(1).strip()[:500]

        detail_texts = self._extract_detail_texts(h)
        for label, key in [('分类', 'vod_class'), ('地区', 'vod_area'),
                           ('年份', 'vod_year'), ('主演', 'vod_actor'),
                           ('导演', 'vod_director'), ('更新', 'vod_remarks')]:
            val = detail_texts.get(label, "")
            if val:
                d[key] = val

        score = re.search(r'pic-tag[^>]*>(\d+\.?\d*)\s*分', h)
        if score and not d["vod_remarks"]:
            d["vod_remarks"] = score.group(1) + "分"

        sources = re.findall(r'<a\s+href="#playlist(\d+)"\s+data-toggle="tab">([^<]+)</a>', h)
        boxes = re.findall(
            r'<div\s+id="playlist(\d+)"[^>]*>(.*?)</div>',
            h, re.S,
        )
        pf, pu = [], []
        src_map = {sid: name for sid, name in sources}
        for sid, box_html in boxes:
            eps = re.findall(
                r'href="(/act/(\d+)/(\d+)/(\d+)\.html)"[^>]*>([^<]+)</a>', box_html
            )
            if eps:
                name = src_map.get(sid, f"线路{sid}")
                pf.append(name)
                eps.sort(key=lambda x: int(x[3]) if x[3].isdigit() else 0)
                links = []
                for _, drama_id, src_id, ep_id, ep_name in eps:
                    ep_name = ep_name.strip()
                    links.append(f"{ep_name}${HOST}/act/{drama_id}/{src_id}/{ep_id}.html")
                pu.append("#".join(links))
        if pf:
            d["vod_play_from"] = "$$$".join(pf)
            d["vod_play_url"] = "$$$".join(pu)

        return {"list": [d]}

    def searchContent(self, key, quick=False, pg="1"):
        try:
            url = f"{HOST}/lookup2.html?wd={quote(str(key))}"
            h = self._fetch_page(url)
            return {"list": self._parse_items(h)}
        except:
            return {"list": []}

    def playerContent(self, flag, id, vipFlags=None):
        u = str(id)
        if not u.startswith('http'):
            return {"parse": 0, "url": ""}
        try:
            h = self._fetch_page(u)
            m = re.search(r'player_aaaa=(\{.*?\})\s*</script>', h, re.S)
            if not m:
                m = re.search(r'var\s+player_aaaa=(\{.*?\});', h, re.S)
            if m:
                data = json.loads(m.group(1))
                video_url = data.get("url", "")
                encrypt = data.get("encrypt", 0)
                if encrypt == 0 and video_url:
                    return {"parse": 0, "url": video_url, "header": {"User-Agent": UA, "Referer": HOST + "/"}}
                elif encrypt == 1 and video_url:
                    from urllib.parse import unquote
                    return {"parse": 0, "url": unquote(video_url), "header": {"User-Agent": UA, "Referer": HOST + "/"}}
                elif encrypt == 2 and video_url:
                    import base64
                    from urllib.parse import unquote
                    decoded = base64.b64decode(unquote(video_url)).decode('utf-8')
                    return {"parse": 0, "url": decoded, "header": {"User-Agent": UA, "Referer": HOST + "/"}}
                elif video_url:
                    return {"parse": 0, "url": video_url, "header": {"User-Agent": UA, "Referer": HOST + "/"}}
        except:
            pass
        return {"parse": 1, "url": u, "header": {"User-Agent": UA, "Referer": HOST + "/"}}

    def localProxy(self, param=None):
        return [200, "text/plain", {}, b""]


    def _fetch_page(self, url):
        import requests as _rq
        _s = _rq.Session()
        _s.headers.update({
            'User-Agent': UA,
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9,en;q=0.8',
            'Accept-Encoding': 'gzip, deflate',
            'Referer': HOST + '/',
        })
        r = _s.get(url, timeout=10, allow_redirects=True)
        r.encoding = 'utf-8'
        return r.text

    def _parse_items(self, html):
        items, seen = [], set()
        for m in re.finditer(r'<a\b[^>]*href="/drama/(\d+)\.html"[^>]*>', html or ""):
            vid = m.group(1)
            if vid in seen:
                continue
            tag = m.group(0)
            title_m = re.search(r'title="([^"]*)"', tag)
            pic_m = re.search(r'data-original="([^"]+)"', tag) or re.search(r'background:\s*url\(([^)]+)\)', tag)
            if not title_m or not pic_m:
                continue
            title = title_m.group(1).replace("在线观看", "").strip()
            if not title or len(title) > 100:
                continue
            seen.add(vid)
            after = html[m.end():m.end() + 1500]
            remark = re.search(r'pic-text[^>]*>([^<]+)<', after)
            items.append({
                "vod_id": str(vid),
                "vod_name": title[:50],
                "vod_pic": pic_m.group(1).strip().strip("'\""),
                "vod_remarks": remark.group(1).strip() if remark else "",
            })
        if items:
            return items

        for m in re.finditer(
            r'class="myui-vodlist__thumb[^"]*"[^>]*href="/drama/(\d+)\.html"'
            r'[^>]*title="([^"]*)"[^>]*background:\s*url\(([^)]+)\)',
            html,
        ):
            vid = m.group(1)
            if vid in seen:
                continue
            seen.add(vid)
            title = m.group(2).replace("在线观看", "").strip()
            if not title or len(title) > 100:
                continue
            after = html[m.end():m.end() + 1500]
            remark = re.search(r'pic-text[^>]*>([^<]+)<', after)
            items.append({
                "vod_id": vid,
                "vod_name": title[:50],
                "vod_pic": m.group(3).strip(),
                "vod_remarks": remark.group(1).strip() if remark else "",
            })

        if not items:
            for m in re.finditer(
                r'class="myui-vodlist__thumb[^"]*lazyload[^"]*"[^>]*'
                r'title="([^"]*)"[^>]*data-original="([^"]+)"',
                html,
            ):
                chunk = html[m.start():m.end() + 500]
                vid_m = re.search(r'href="/drama/(\d+)\.html"', chunk)
                if not vid_m:
                    continue
                vid = vid_m.group(1)
                if vid in seen:
                    continue
                seen.add(vid)
                title = m.group(1).replace("在线观看", "").strip()
                if not title or len(title) > 100:
                    continue
                after = html[m.end():m.end() + 1500]
                remark = re.search(r'pic-text[^>]*>([^<]+)<', after)
                items.append({
                    "vod_id": vid,
                    "vod_name": title[:50],
                    "vod_pic": m.group(2).strip(),
                    "vod_remarks": remark.group(1).strip() if remark else "",
                })

        if not items:
            for m in re.finditer(
                r'class="myui-vodlist__thumb[^"]*picture[^"]*"[^>]*'
                r'href="/act/(\d+)/\d+/\d+\.html"[^>]*title="([^"]*)"[^>]*'
                r'data-original="([^"]+)"',
                html,
            ):
                vid = m.group(1)
                if not vid or vid in seen:
                    continue
                seen.add(vid)
                title = m.group(2).replace("在线观看", "").strip()
                if not title or len(title) > 100:
                    continue
                after = html[m.end():m.end() + 1500]
                remark = re.search(r'pic-text[^>]*>([^<]+)<', after)
                items.append({
                    "vod_id": vid,
                    "vod_name": title[:50],
                    "vod_pic": m.group(3).strip(),
                    "vod_remarks": remark.group(1).strip() if remark else "",
                })
        return items

    def _pagecount(self, html, current_page=1):
        m = re.search(r'(\d+)\s*/\s*(\d+)', html)
        if m:
            total = int(m.group(2))
            if total > 0:
                return total
        pages = re.findall(r'/cast/\d+-(\d+)\.html', html)
        if pages:
            return max(int(p) for p in pages)
        return current_page

    def _extract_detail_texts(self, html):
        result = {}
        detail_area = re.search(
            r'myui-content__detail(.*?)(?=myui-content__operate|id="playlist|tab-content)',
            html, re.S,
        )
        if not detail_area:
            return result
        text = detail_area.group(1)

        for label in ['分类', '地区', '年份', '主演', '导演', '更新', '类型']:
            pattern = label + r'[：:]\s*</span>\s*(.*?)(?=<span|</p>|</div>|$)'
            m = re.search(pattern, text, re.S)
            if m:
                raw = m.group(1)
                vals = re.findall(r'>([^<]+)<', raw)
                cleaned = [v.strip().replace('\xa0', '').replace('&nbsp;', '').strip() for v in vals if v.strip() and v.strip() not in ['', '\xa0']]
                cleaned = [v for v in cleaned if v]
                if cleaned:
                    result[label] = "，".join(cleaned) if label in ('主演', '导演') else cleaned[0]
        return result
