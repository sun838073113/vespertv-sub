import sys
import re
import requests
from urllib.parse import quote, unquote
from bs4 import BeautifulSoup
sys.path.append('..')
from base.spider import Spider
class Spider(Spider):
    def getName(self):
        return "有声骚麦"
    def init(self, extend=""):
        self.host = "https://www.yssm5.xyz"
        self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept-Encoding": "gzip, deflate",
            "Referer": self.host + "/",
        })
    def isVideoFormat(self, url):
        return any(x in str(url).lower() for x in ['.mp3', '.m4a', '.aac', '.m3u8', '.mp4'])
    def manualVideoCheck(self):
        return False
    def _fetch(self, url):
        try:
            r = self.session.get(url, timeout=8)
            r.encoding = "utf-8"
            return r.text
        except Exception:
            return ""
    def _abs(self, url):
        if not url:
            return ""
        if url.startswith(("http://", "https://")):
            return url
        if url.startswith("//"):
            return "https:" + url
        return self.host + (url if url.startswith("/") else "/" + url)
    def _cards(self, html):
        soup = BeautifulSoup(html, 'html.parser')
        out, seen = [], set()
        for a in soup.find_all('a', href=re.compile(r'/read/\d+\.html')):
            m = re.search(r'/read/(\d+)\.html', a.get('href', ''))
            if not m or m.group(1) in seen:
                continue
            title = (a.get('title') or a.get_text(strip=True)).strip()
            if not title:
                continue
            seen.add(m.group(1))
            img = a.find('img')
            pic = self._abs(img.get('src') or img.get('data-original') or '') if img else ''
            out.append({"vod_id": m.group(1), "vod_name": title, "vod_pic": pic, "vod_remarks": ""})
        return out
    def _pagecount(self, html, pg):
        nums = [int(x) for x in re.findall(r'[?&]page=(\d+)', html)]
        return max(nums + [pg])
    def homeContent(self, filter=False):
        classes = [
            {"type_id": "c1796985329", "type_name": "有声连载"},
            {"type_id": "c1796985340", "type_name": "单章小说"},
            {"type_id": "c1796985367", "type_name": "淫词艳曲"},
            {"type_id": "novels", "type_name": "全部小说"},
            {"type_id": "rank", "type_name": "人气榜"},
            {"type_id": "author_list", "type_name": "主播列表"},
        ]
        return {"class": classes, "list": self.homeVideoContent().get("list", [])}
    def homeVideoContent(self):
        html = self._fetch(self.host + "/")
        return {"list": self._cards(html)[:30]}
    def categoryContent(self, tid, pg="1", filter=False, extend=None):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        if tid == "author_list":
            html = self._fetch(f"{self.host}/author.php?page={pg}")
            soup = BeautifulSoup(html, 'html.parser')
            items, seen = [], set()
            for a in soup.find_all('a', href=re.compile(r'/author\.php\?name=')):
                name = a.get('title') or a.get_text(strip=True)
                if not name or name in seen:
                    continue
                seen.add(name)
                items.append({"vod_id": "author:" + name, "vod_name": name, "vod_pic": "", "vod_remarks": "主播"})
            pc = self._pagecount(html, pg)
            return {"list": items, "page": pg, "pagecount": pc, "limit": len(items) or 20, "total": pc * (len(items) or 20)}
        if tid == "novels":
            url = f"{self.host}/novels.php?page={pg}"
        elif tid == "rank":
            url = f"{self.host}/rank.php?type=hot&range=all"
        else:
            url = f"{self.host}/category.php?slug={quote(str(tid))}&page={pg}"
        html = self._fetch(url)
        items = self._cards(html)
        pc = self._pagecount(html, pg) if tid != "rank" else pg
        return {"list": items, "page": pg, "pagecount": pc, "limit": len(items) or 20, "total": pc * (len(items) or 20)}
    def _audio(self, html):
        soup = BeautifulSoup(html, 'html.parser')
        audio = soup.find('audio')
        if audio:
            src = audio.get('src') or (audio.find('source').get('src') if audio.find('source') else '')
            if src:
                return self._abs(src)
        m = re.search(r'["\']([^"\']+\.(?:mp3|m4a|aac)(?:\?[^"\']*)?)["\']', html)
        return self._abs(m.group(1)) if m else ""
    def detailContent(self, ids=None):
        if not ids:
            return {"list": []}
        vid = str(ids[0])
        if vid.startswith("author:"):
            name = vid[7:]
            html = self._fetch(f"{self.host}/author.php?name={quote(name)}")
            works = self._cards(html)
            if not works:
                return {"list": []}
            return {"list": [{"vod_id": vid, "vod_name": f"主播 {name} 的作品", "vod_pic": "", "vod_content": "", "vod_play_from": "有声骚麦", "vod_play_url": "#".join(f"{w['vod_name']}${w['vod_id']}" for w in works)}]}
        html = self._fetch(f"{self.host}/read/{quote(vid)}.html")
        if not html:
            return {"list": []}
        soup = BeautifulSoup(html, 'html.parser')
        t = soup.select_one('h1') or soup.select_one('title')
        title = re.sub(r'\s+', ' ', t.get_text(strip=True)) if t else f"音频{vid}"
        title = title.split(' - ')[0].strip()
        audio_url = self._audio(html)
        return {"list": [{"vod_id": vid, "vod_name": title, "vod_pic": "", "vod_content": "", "vod_play_from": "有声骚麦", "vod_play_url": f"第1集${audio_url}" if audio_url else ""}]}
    def playerContent(self, flag, id, vipFlags=None):
        target = str(id).split('$', 1)[-1]
        if target.isdigit():
            html = self._fetch(f"{self.host}/read/{target}.html")
            audio_url = self._audio(html) if html else ""
            if audio_url:
                return {"parse": 0, "url": audio_url, "header": {"Referer": self.host + "/", "User-Agent": self.session.headers["User-Agent"]}}
            return {"parse": 0, "url": "", "header": {}}
        if not target.startswith('http'):
            target = self._abs(target)
        return {"parse": 0 if self.isVideoFormat(target) else 1, "url": target, "header": {"Referer": self.host + "/", "User-Agent": self.session.headers["User-Agent"]}}
    def searchContent(self, key, quick=False, pg="1"):
        try:
            pg = max(1, int(pg))
        except Exception:
            pg = 1
        html = self._fetch(f"{self.host}/search.php?q={quote(str(key))}&page={pg}")
        items = self._cards(html)
        pc = self._pagecount(html, pg)
        return {"list": items, "page": pg, "pagecount": pc, "limit": len(items) or 20, "total": pc * (len(items) or 20)}
    def localProxy(self, param=None):
        return [404, "text/plain", ""]
