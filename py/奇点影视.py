import re
import json
import base64
from urllib.parse import quote, unquote, urljoin
try:
    import requests
except ImportError:
    requests = None
try:
    from base.spider import Spider as BaseSpider
except ImportError:
    BaseSpider = object
class Spider(BaseSpider):
    def __init__(self):
        self.hosts = ["https://www.qdys2.cc", "https://www.qdys3.cc", "https://www.qdys4.cc", "https://www.qdys5.cc", "https://www.qdys6.cc"]
        self.host = self.hosts[0]
        self.header = {"User-Agent": "Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Mobile Safari/537.36", "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8", "Accept-Language": "zh-CN,zh;q=0.9", "Accept-Encoding": "gzip, deflate", "Cookie": "qd_route_verified=1", "Referer": "https://www.qdys2.cc/"}
        self._home_cache = None
    def getName(self):
        return "奇点影视"
    def init(self, extend=""):
        if isinstance(extend, str) and extend.startswith("http"):
            self.host = extend.rstrip("/")
            self.header["Referer"] = self.host + "/"
        return True
    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4|flv|mkv|avi|ts)(\?|$)", (url or "").lower()))
    def manualVideoCheck(self):
        return False
    def _txt(self, url, timeout=12, referer=""):
        if requests is None:
            return ""
        headers = dict(self.header)
        if referer:
            headers["Referer"] = referer
        urls = [url]
        for h in self.hosts:
            if url.startswith(self.host) and h != self.host:
                urls.append(h + url[len(self.host):])
        for u in urls:
            try:
                r = requests.get(u, headers=headers, timeout=timeout, verify=False)
                r.encoding = "utf-8"
                if r.status_code == 200 and "route-transfer" not in r.url and len(r.text) > 2000:
                    for h in self.hosts:
                        if u.startswith(h):
                            self.host = h
                            self.header["Referer"] = h + "/"
                    return r.text
            except Exception:
                pass
        return ""
    def _abs(self, u):
        u = (u or "").strip().replace("&amp;", "&")
        if u.startswith("//"):
            return "https:" + u
        return urljoin(self.host + "/", u)
    def _cards(self, html):
        out = []
        seen = set()
        for m in re.finditer(r'<a[^>]+href="(/v/([^"/]+)\.html)"([^>]*)>(.*?)</a>', html or "", re.S):
            vid = m.group(2)
            attrs = m.group(3)
            body = m.group(4)
            name = ""
            nm = re.search(r'title="([^"]+)"', attrs) or re.search(r'aria-label="查看《([^》]+)》', attrs) or re.search(r'<img[^>]+alt="([^"]+)"', body)
            if nm:
                name = re.sub(r"<[^>]+>", "", nm.group(1)).strip()
            if not name or vid in seen:
                continue
            pic = ""
            fm = re.search(r'data-image-fallbacks="[^"]*?&quot;(https?://[^&"]+)', body)
            pm = re.search(r'<img[^>]+src="([^"]+)"', body)
            if fm:
                pic = fm.group(1)
            elif pm:
                pic = self._abs(pm.group(1))
            rm = re.search(r'vod-item-status[^>]*>([^<]+)<', body)
            seen.add(vid)
            out.append({"vod_id": vid, "vod_name": name, "vod_pic": pic, "vod_remarks": rm.group(1).strip() if rm else ""})
        return out
    def _filters(self):
        area = ["大陆", "香港", "台湾", "美国", "韩国", "日本", "泰国", "英国"]
        year = [str(y) for y in range(2026, 2016, -1)]
        classes = {"1": ["动作", "喜剧", "爱情", "科幻", "恐怖", "剧情", "战争", "警匪", "犯罪", "动画", "奇幻", "武侠", "冒险", "枪战", "悬疑", "惊悚", "经典", "青春", "文艺", "微电影", "古装", "历史", "运动", "农村", "儿童", "网络电影"], "2": ["古装", "战争", "喜剧", "家庭", "犯罪", "动作", "奇幻", "剧情", "历史", "经典", "都市", "偶像", "军旅", "律政", "悬疑", "武侠", "科幻", "言情", "谍战"], "3": ["真人秀", "脱口秀", "选秀", "美食", "旅游", "音乐", "访谈", "晚会", "文化"], "4": ["热血", "科幻", "冒险", "搞笑", "推理", "恋爱", "校园", "治愈", "机战", "魔法", "竞技", "奇幻"], "20": ["人文", "军事", "历史", "探案", "社会", "科技", "美食", "自然"], "38": ["足球", "篮球", "网球", "乒乓球", "台球", "F1", "综合", "其他"]}
        result = {}
        for tid, cls in classes.items():
            result[tid] = [{"key": "class", "name": "类型", "value": [{"n": "全部", "v": ""}] + [{"n": c, "v": c} for c in cls]}, {"key": "area", "name": "地区", "value": [{"n": "全部", "v": ""}] + [{"n": a, "v": a} for a in area]}, {"key": "year", "name": "年份", "value": [{"n": "全部", "v": ""}] + [{"n": y, "v": y} for y in year]}]
        result["36"] = []
        return result
    def homeContent(self, filter=True):
        classes = [{"type_id": "1", "type_name": "电影"}, {"type_id": "2", "type_name": "电视剧"}, {"type_id": "3", "type_name": "综艺"}, {"type_id": "4", "type_name": "动漫"}, {"type_id": "20", "type_name": "纪录片"}, {"type_id": "36", "type_name": "短剧"}, {"type_id": "38", "type_name": "体育"}]
        lst = self.homeVideoContent().get("list", [])
        result = {"class": classes, "list": lst}
        if filter:
            result["filters"] = self._filters()
        return result
    def homeVideoContent(self):
        if self._home_cache:
            return {"list": self._home_cache}
        html = self._txt(self.host + "/", timeout=10)
        lst = self._cards(html)[:36]
        if lst:
            self._home_cache = lst
        return {"list": lst}
    def categoryContent(self, tid, pg, filter=True, extend=None):
        try:
            page = int(pg)
        except Exception:
            page = 1
        ext = extend if isinstance(extend, dict) else {}
        params = []
        for key in ("class", "area", "year"):
            if ext.get(key):
                params.append(key + "=" + quote(str(ext[key])))
        if params:
            url = self.host + "/t/" + str(tid) + "/s/?" + "&".join(params) + "&page=" + str(page)
        else:
            url = self.host + "/t/" + str(tid) + "/?page=" + str(page)
        html = self._txt(url, timeout=12)
        lst = self._cards(html)
        pagecount = page
        pages = [int(x) for x in re.findall(r"[?&]page=(\d+)", html or "")]
        if pages:
            pagecount = max(pages)
        elif lst:
            pagecount = page + 1
        return {"list": lst, "page": page, "pagecount": pagecount, "limit": len(lst) or 24, "total": pagecount * (len(lst) or 24)}
    def searchContent(self, key, quick=False, pg="1"):
        try:
            page = int(pg)
        except Exception:
            page = 1
        url = self.host + "/search?wd=" + quote(str(key)) + ("&page=" + str(page) if page > 1 else "")
        html = self._txt(url, timeout=12)
        lst = self._cards(html)
        return {"list": lst, "page": page, "pagecount": page + 1 if lst else page, "limit": len(lst) or 24, "total": len(lst)}
    def searchContentPage(self, key, quick=False, pg="1"):
        return self.searchContent(key, quick, pg)
    def detailContent(self, ids):
        vid = str(ids[0] if isinstance(ids, (list, tuple)) and ids else ids).strip()
        if vid.startswith("http"):
            m = re.search(r"/v/([^/]+)\.html", vid)
            vid = m.group(1) if m else vid
        url = self.host + "/v/" + vid + ".html"
        html = self._txt(url, timeout=12)
        if not html:
            return {"list": []}
        name_m = re.search(r"<h1[^>]*>(.*?)</h1>", html, re.S)
        name = re.sub(r"<[^>]+>", "", name_m.group(1)).strip() if name_m else vid
        pic_m = re.search(r'property="og:image" content="([^"]+)"', html)
        pic = self._abs(pic_m.group(1)) if pic_m else ""
        fb_m = re.search(r'data-image-fallbacks="[^"]*?&quot;(https?://[^&"]+)', html)
        if fb_m:
            pic = fb_m.group(1)
        desc_m = re.search(r'property="og:description" content="([^"]+)"', html)
        desc = desc_m.group(1).strip() if desc_m else ""
        tabs = re.findall(r'aria-controls="ewave-playlist-(\d+)"[^>]*>.*?<span>([^<]+)</span>', html, re.S)
        play_from = []
        play_url = []
        if tabs:
            for idx, line in tabs:
                block_m = re.search(r'id="ewave-playlist-' + idx + r'"(.*?)</ul>', html, re.S)
                eps = []
                if block_m:
                    for em in re.finditer(r'<a[^>]+href="(/p/[^"]+)"[^>]*>(.*?)</a>', block_m.group(1), re.S):
                        ep_name = re.sub(r"<[^>]+>", "", em.group(2)).strip() or "播放"
                        eps.append(ep_name + "$" + em.group(1))
                if eps:
                    play_from.append(line.strip())
                    play_url.append("#".join(eps))
        if not play_url:
            eps = []
            for em in re.finditer(r'<a[^>]+href="(/p/[^"]+)"[^>]*>(.*?)</a>', html, re.S):
                ep_name = re.sub(r"<[^>]+>", "", em.group(2)).strip() or "播放"
                item = ep_name + "$" + em.group(1)
                if item not in eps:
                    eps.append(item)
            if eps:
                play_from = ["高清线路"]
                play_url = ["#".join(eps)]
        vod = {"vod_id": vid, "vod_name": name, "vod_pic": pic, "vod_remarks": "", "vod_year": "", "vod_area": "", "vod_actor": "", "vod_director": "", "vod_content": desc, "vod_play_from": "$$$".join(play_from), "vod_play_url": "$$$".join(play_url)}
        return {"list": [vod]}
    def _decode_url(self, data):
        try:
            url = data.get("url") or ""
            enc = data.get("encrypt") or 0
            if enc == 1:
                url = unquote(url)
            elif enc == 2:
                url = unquote(base64.b64decode(url).decode("utf-8"))
            return url.replace("\\/", "/")
        except Exception:
            return ""
    def playerContent(self, flag, id, vipFlags=None):
        pid = str(id or "").strip()
        headers = {"User-Agent": self.header["User-Agent"], "Referer": self.host + "/"}
        if pid.startswith("http") and self.isVideoFormat(pid):
            return {"parse": 0, "url": pid, "header": headers}
        play_url = self._abs(pid)
        html = self._txt(play_url, timeout=12, referer=self.host + "/")
        if html:
            m = re.search(r"player_aaaa\s*=\s*(\{.*?\})\s*</script>", html, re.S)
            if m:
                try:
                    direct = self._decode_url(json.loads(m.group(1)))
                    if direct.startswith("http"):
                        if self.isVideoFormat(direct):
                            return {"parse": 0, "url": direct, "header": headers}
                        play_url = direct
                except Exception:
                    pass
            m3 = re.search(r'https?://[^"\'\s\\]+\.m3u8[^"\'\s\\]*', html)
            if m3:
                return {"parse": 0, "url": m3.group(0).replace("\\/", "/"), "header": headers}
            iframe = re.search(r'<iframe[^>]+src="([^"]+)"', html)
            if iframe:
                inner = self._txt(self._abs(iframe.group(1)), timeout=12, referer=play_url)
                m3 = re.search(r'https?://[^"\'\s\\]+\.m3u8[^"\'\s\\]*', inner or "")
                if m3:
                    return {"parse": 0, "url": m3.group(0).replace("\\/", "/"), "header": headers}
        return {"parse": 1, "url": play_url, "header": headers}
    def localProxy(self, param):
        return [404, "text/plain", "not found"]
