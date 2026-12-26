import re
import json
import requests
import time
import urllib3
from urllib.parse import quote, urljoin
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)
from base.spider import Spider
class Spider(Spider):
    BASE_URL = "https://www.yycm8.homes"
    SITE_PATH = "/cn/home/web"
    FALLBACK_CATES = [
        {"type_id": "20", "type_name": "华语自拍"},
        {"type_id": "25", "type_name": "精选字幕"},
        {"type_id": "21", "type_name": "精品传媒"},
        {"type_id": "27", "type_name": "骑兵有码"},
        {"type_id": "33", "type_name": "另类重口"},
        {"type_id": "35", "type_name": "二次元动漫"},
        {"type_id": "23", "type_name": "探花约炮"},
        {"type_id": "37", "type_name": "成人AI短剧"},
        {"type_id": "26", "type_name": "亚洲无码"},
        {"type_id": "22", "type_name": "黑料吃瓜"},
        {"type_id": "34", "type_name": "欧美无码"},
        {"type_id": "32", "type_name": "多人淫乱"},
        {"type_id": "24", "type_name": "直播大秀"},
        {"type_id": "28", "type_name": "丝袜诱惑"},
        {"type_id": "36", "type_name": "三级电影"},
    ]
    def init(self, extend=""):
        self.ua = (
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
            "AppleWebKit/537.36 (KHTML, like Gecko) "
            "Chrome/124.0.0.0 Safari/537.36"
        )
        self.headers = {
            "User-Agent": self.ua,
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "zh-CN,zh;q=0.9",
            "Accept-Encoding": "gzip, deflate",
            "Referer": self.BASE_URL + "/",
        }
        self.host = self.BASE_URL
        self.site_path = self.SITE_PATH
        self.classes = []
        self._home_html = ""
        self.sess = requests.Session()
        self._fetch_categories()
    @staticmethod
    def name():
        return "YYCM影视"
    def getName(self):
        return "YYCM影视"
    def isVideoFormat(self, url):
        return False
    def manualVideoCheck(self):
        return False
    def destroy(self):
        pass
    def localProxy(self, param):
        return None
    def _fetch_categories(self):
        html = self._home_html or self._get(self.host + self.site_path + "/")
        self._home_html = html
        if html:
            matches = re.findall(
                r'href="[^"]*/index\.php/vod/type/id/(\d+)\.html"[^>]*>([^<]+)',
                html)
            seen = set()
            for tid, tname in matches:
                tname = tname.strip()
                if tid not in seen and tname and len(tname) < 10:
                    seen.add(tid)
                    self.classes.append(
                        {"type_id": tid, "type_name": tname})
        if not self.classes:
            self.classes = list(self.FALLBACK_CATES)
    def _get(self, url, timeout=12):
        for attempt in range(2):
            try:
                r = self.sess.get(url, headers=self.headers, timeout=timeout, verify=False)
                if r.status_code == 200 and r.text:
                    r.encoding = "utf-8"
                    return r.text
                if r.status_code == 429 and attempt < 1:
                    time.sleep(2)
                    continue
            except Exception:
                pass
        return ""
    def _parse_video_list(self, html):
        vid_map = {}
        for m in re.finditer(
            r'<a[^>]*href="[^"]*vod/play/id/(\d+)[^"]*"[^>]*>([\s\S]*?)</a>',
                html):
            vid = m.group(1)
            block = m.group(0)
            if vid not in vid_map:
                vid_map[vid] = {"vod_id": vid, "vod_name": "", "vod_pic": "", "vod_remarks": ""}
            if not vid_map[vid]["vod_name"]:
                tm = re.search(r'title="([^"]*)"', block)
                if tm and tm.group(1).strip():
                    vid_map[vid]["vod_name"] = tm.group(1).strip()
            if not vid_map[vid]["vod_name"]:
                am = re.search(r'alt="([^"]*)"', block)
                if am and am.group(1).strip():
                    vid_map[vid]["vod_name"] = am.group(1).strip()
            if not vid_map[vid]["vod_name"]:
                am2 = re.search(r'align="([^"]*)"', block)
                if am2 and am2.group(1).strip():
                    vid_map[vid]["vod_name"] = am2.group(1).strip()
            if not vid_map[vid]["vod_name"]:
                hm = re.search(r'<h[23][^>]*>([^<]*)</h[23]>', block)
                if hm and hm.group(1).strip():
                    vid_map[vid]["vod_name"] = hm.group(1).strip()
            if not vid_map[vid]["vod_pic"]:
                im = re.search(r'data-echo="([^"]*)"', block)
                if im:
                    vid_map[vid]["vod_pic"] = im.group(1)
            if not vid_map[vid]["vod_pic"]:
                im = re.search(r'data-background="([^"]*)"', block)
                if im:
                    vid_map[vid]["vod_pic"] = im.group(1)
            if not vid_map[vid]["vod_pic"]:
                im = re.search(r'data-original="([^"]*)"', block)
                if im:
                    vid_map[vid]["vod_pic"] = im.group(1)
            if not vid_map[vid]["vod_pic"]:
                im = re.search(r'<img[^>]*src="([^"]*)"', block)
                if im and "template" not in im.group(1) and "pic.png" not in im.group(1):
                    vid_map[vid]["vod_pic"] = im.group(1)
            if not vid_map[vid]["vod_remarks"]:
                rm = re.search(r'<label[^>]*>([^<]*)</label>', block)
                if rm:
                    vid_map[vid]["vod_remarks"] = rm.group(1).strip()
            if not vid_map[vid]["vod_remarks"]:
                rm2 = re.search(r'class="video-tips[^"]*"[^>]*>([^<]*)', block)
                if rm2:
                    vid_map[vid]["vod_remarks"] = rm2.group(1).strip()
        return [v for v in vid_map.values() if v["vod_name"]]
    def _parse_page_count(self, html, tid):
        pages = re.findall(
            r'/vod/show/id/%s/page/(\d+)\.html' % re.escape(str(tid)), html)
        return max(int(p) for p in pages) if pages else 1
    def homeContent(self, filter):
        classes = [{"type_name": c["type_name"], "type_id": c["type_id"]}
                   for c in self.classes]
        result = {"class": classes, "list": [], "filters": {}}
        html = self._home_html or self._get(self.host + self.site_path + "/")
        if html:
            videos = self._parse_video_list(html)
            result["list"] = videos[:30]
        return result
    def homeVideoContent(self):
        html = self._home_html or self._get(self.host + self.site_path + "/")
        return {"list": self._parse_video_list(html)[:30] if html else []}
    def categoryContent(self, tid, pg, filter, extend):
        tid = str(tid)
        page = int(pg) if str(pg).isdigit() and int(pg) > 0 else 1
        if page <= 1:
            url = "%s%s/index.php/vod/type/id/%s.html" % (
                self.host, self.site_path, tid)
        else:
            url = "%s%s/index.php/vod/show/id/%s/page/%d.html" % (
                self.host, self.site_path, tid, page)
        html = self._get(url)
        if not html:
            return {"list": [], "page": page, "pagecount": 1,
                    "limit": 30, "total": 0}
        videos = self._parse_video_list(html)
        pagecount = self._parse_page_count(html, tid)
        return {
            "list": videos,
            "page": page,
            "pagecount": max(pagecount, 1),
            "limit": 30,
            "total": max(pagecount * 30, len(videos)),
        }
    def detailContent(self, ids):
        if not ids:
            return {"list": []}
        vid = str(ids[0]).strip()
        url = "%s%s/index.php/vod/play/id/%s/sid/1/nid/1.html" % (
            self.host, self.site_path, vid)
        html = self._get(url)
        if not html:
            return {"list": []}
        name = ""
        kw_m = re.search(
            r'<meta\s+name="keywords"\s+content="([^"]*)"', html)
        if kw_m:
            name = kw_m.group(1).split("-")[0].strip()
        if not name:
            title_m = re.search(r'<title>(.*?)</title>', html, re.S)
            if title_m:
                name = title_m.group(1).split("-")[0].strip()
        pic = ""
        bp = re.search(r'bdPic\s*:\s*[\'"]([^\'"]+)[\'"]', html)
        if bp:
            pic = bp.group(1)
        if not pic:
            de = re.search(r'data-echo="([^"]*)"', html)
            if de:
                pic = de.group(1)
        if not pic:
            db = re.search(r'data-background="([^"]*)"', html)
            if db:
                pic = db.group(1)
        if not pic:
            do = re.search(r'data-original="([^"]*)"', html)
            if do:
                pic = do.group(1)
        if not pic:
            for im_m in re.finditer(
                r'<img[^>]*src="([^"]*)"[^>]*', html):
                candidate = im_m.group(1)
                if "template" not in candidate and "pic.png" not in candidate:
                    pic = candidate
                    break
        if pic and not pic.startswith("http"):
            pic = urljoin(self.host, pic)
        desc = ""
        dm = re.search(
            r'<div[^>]*class="[^"]*(?:vod-content|content-desc|detail)[^"]*"[^>]*>([\s\S]*?)</div>',
            html)
        if dm:
            desc = re.sub(r'<[^>]+>', '', dm.group(1)).strip()
        play_url = ""
        pd = re.search(r'player_data\s*=\s*(\{.*?\})\s*;?\s*</script>', html, re.S)
        if pd:
            try:
                pdata = json.loads(pd.group(1))
                raw = pdata.get("url", "")
                play_url = raw.replace("\\/", "/")
            except Exception:
                pass
        if not play_url:
            m1 = re.search(r'"url"\s*:\s*"([^"]*)"', html)
            if m1:
                play_url = m1.group(1).replace("\\/", "/")
        if not play_url:
            m3 = re.search(r'(https?://[^\s"\'<>]+\.m3u8[^\s"\'<>]*)', html)
            if m3:
                play_url = m3.group(1)
        ep_area = re.search(
            r'class="filmSelectWrap"[\s\S]*?<ul>([\s\S]*?)</ul>', html)
        episodes = []
        if ep_area:
            episodes = re.findall(
                r'<a[^>]*data-episode="(\d+)"[^>]*'
                r'href="([^"]*vod/play/id/(\d+)[^"]*)"[^>]*>([^<]*)</a>',
                ep_area.group(1))
        if episodes and len(episodes) > 1:
            play_list = []
            for ep_num, ep_url, ep_vid, ep_name in episodes:
                ep_name = ep_name.strip() or ("第%s集" % ep_num)
                if not ep_url.startswith("http"):
                    ep_url = self.host + ep_url
                play_list.append("%s$%s" % (ep_name, ep_url))
            vod_play_url = "#".join(play_list)
        else:
            vod_play_url = "播放$%s" % play_url if play_url else ""
        vod = {
            "vod_id": vid,
            "vod_name": name,
            "vod_pic": pic,
            "vod_content": desc,
            "vod_play_from": "YYCM影视",
            "vod_play_url": vod_play_url,
            "type_name": "",
        }
        return {"list": [vod]}
    def searchContent(self, key, quick, pg="1"):
        page = int(pg) if str(pg).isdigit() and int(pg) > 0 else 1
        url = "%s%s/index.php/vod/search.html?wd=%s" % (
            self.host, self.site_path, quote(key))
        if page > 1:
            url += "&page=%d" % page
        html = self._get(url)
        if not html:
            return {"list": [], "page": page, "pagecount": 1}
        videos = self._parse_video_list(html)
        pagecount = 1
        pc = re.findall(r'/page/(\d+)\.html', html)
        if pc:
            pagecount = max(int(p) for p in pc)
        return {
            "list": videos,
            "page": page,
            "pagecount": max(pagecount, 1),
            "limit": 30,
            "total": max(pagecount * 30, len(videos)),
        }
    def playerContent(self, flag, id, vipFlags):
        url = str(id).strip()
        if "vod/play/id/" in url:
            html = self._get(url)
            if html:
                pd = re.search(
                    r'player_data\s*=\s*(\{.*?\})\s*;?\s*</script>',
                    html, re.S)
                if pd:
                    try:
                        pdata = json.loads(pd.group(1))
                        m3u8 = pdata.get("url", "").replace("\\/", "/")
                        if m3u8:
                            url = m3u8
                    except Exception:
                        pass
                if "vod/play/id/" in url:
                    m1 = re.search(r'"url"\s*:\s*"([^"]*)"', html)
                    if m1:
                        url = m1.group(1).replace("\\/", "/")
        return {
            "parse": 0,
            "url": url,
            "header": {
                "User-Agent": self.ua,
                "Referer": self.host + "/",
            },
        }
