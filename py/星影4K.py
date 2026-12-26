                      
                       

import sys
import json
import re
import time
import datetime
import urllib.parse
import uuid
import requests

sys.path.append("..")

                                               
try:
    from base.spider import Spider
except ImportError:
    import requests as _requests

    class Spider:
        def __init__(self):
            self._s = _requests.Session()
            self._s.headers.update({
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                              "AppleWebKit/537.36 (KHTML, like Gecko) "
                              "Chrome/120.0.0.0 Safari/537.36",
                "Accept-Encoding": "gzip, deflate",
            })

        def fetch(self, url, headers=None, data=None, timeout=10):
            if data is not None:
                return self._s.post(url, headers=headers, data=data, timeout=min(timeout or 10, 10))
            return self._s.get(url, headers=headers, timeout=min(timeout or 10, 10))

        def post(self, url, headers=None, data=None, timeout=10):
            return self._s.post(url, headers=headers, data=data, timeout=min(timeout or 10, 10))

        def destroy(self):
            pass

              
BASE_URL = "http://43.248.128.122:8080"
UA = ("Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
      "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36")

SOURCE_NAMES = {
    "rose": "\u8d85\u6e05",
    "qq": "\u817e\u8baf\u89c6\u9891",
    "co": "\u5907\u7528\u7ebf\u8def",
    "qiyi": "\u7231\u5947\u827a",
    "youku": "\u4f18\u9177",
    "bilibili": "\u54d4\u54e9\u54d4\u54e9",
    "duanju": "\u77ed\u5267",
    "zijianm3u8": "\u81ea\u5efa",
}

SNIFF_DOMAINS = [
    "v.qq.com", "iqiyi.com", "youku.com", "bilibili.com",
    "mgtv.com", "le.com", "sohu.com", "pptv.com",
    "1905.com", "wasu.cn", "fun.tv", "baidu.com",
]

AREAS = [
    {"n": "\u5168\u90e8", "v": ""},
    {"n": "\u4e2d\u56fd\u5927\u9646", "v": "\u4e2d\u56fd\u5927\u9646"},
    {"n": "\u5185\u5730", "v": "\u5185\u5730"},
    {"n": "\u4e2d\u56fd\u9999\u6e2f", "v": "\u4e2d\u56fd\u9999\u6e2f"},
    {"n": "\u4e2d\u56fd\u53f0\u6e7e", "v": "\u4e2d\u56fd\u53f0\u6e7e"},
    {"n": "\u7f8e\u56fd", "v": "\u7f8e\u56fd"},
    {"n": "\u65e5\u672c", "v": "\u65e5\u672c"},
    {"n": "\u97e9\u56fd", "v": "\u97e9\u56fd"},
    {"n": "\u82f1\u56fd", "v": "\u82f1\u56fd"},
    {"n": "\u6cd5\u56fd", "v": "\u6cd5\u56fd"},
    {"n": "\u5370\u5ea6", "v": "\u5370\u5ea6"},
    {"n": "\u5176\u4ed6", "v": "\u5176\u4ed6"},
]

SORTS = [
    {"n": "\u6700\u65b0", "v": "time"},
    {"n": "\u6700\u70ed", "v": "hits"},
    {"n": "\u8bc4\u5206", "v": "score"},
]

                             
SOURCE_PRIORITY = {
    "rose": 1,
    "duanju": 2,
    "co": 3,
    "zijianm3u8": 4,
    "qq": 5,
    "qiyi": 6,
    "youku": 7,
    "bilibili": 8,
}

LIVE_CATEGORIES = [
    {"n": "\u5168\u90e8", "v": ""},
    {"n": "\u592e\u89c6\u9891\u9053", "v": "\u592e\u89c6\u9891\u9053"},
    {"n": "\u536b\u89c6\u9891\u9053", "v": "\u536b\u89c6\u9891\u9053"},
    {"n": "\u9644\u52a0\u5730\u65b9\u9891\u9053", "v": "\u9644\u52a0\u5730\u65b9\u9891\u9053"},
]

LIVE_TID = "live"

class Spider(Spider):

    def init(self, ext=""):
        self.base_url = BASE_URL
        self.ua = UA
        self.token = ""
        self.refresh_token = ""
        self._token_expire = 0
        self._phone = ""
        self._password = ""
        self._device_id = ""
        self._auth_failed = False
        self._dead_until = 0
        self._home_list = []                    

        if ext:
            ext = ext.strip()
            if ext.startswith("http"):
                self.base_url = ext.rstrip("/")
            else:
                try:
                    ext_data = json.loads(ext)
                    if isinstance(ext_data, dict):
                        self.token = ext_data.get("token", "")
                        self.refresh_token = ext_data.get("refresh_token", "")
                        self._phone = ext_data.get("phone", "")
                        self._password = ext_data.get("password", "")
                        if ext_data.get("base_url"):
                            self.base_url = ext_data["base_url"].rstrip("/")
                except Exception:
                    self.token = ext

        self._rotate_device()

                                            
        if self._phone and self._password and not self.token and not self._auth_failed:
            self._do_login()

        return ""

    def destroy(self):
        pass

                    

    def _do_login(self):
        try:
            post_data = json.dumps({"phone": self._phone, "password": self._password})
            result = self._fetch_json("/api/auth/login-password", post_data=post_data)
            if result.get("code") == 0 and result.get("data"):
                d = result["data"]
                self.token = d.get("access_token", "")
                self.refresh_token = d.get("refresh_token", "")
                expires_in = d.get("expires_in", 7200)
                self._token_expire = time.time() + expires_in - 300             
                self._auth_failed = False
                self._update_auth_header()
                return True
        except Exception:
            pass
        self._auth_failed = True
        return False

    def _do_refresh(self):
        if not self.refresh_token:
            return False
        try:
            post_data = json.dumps({"refresh_token": self.refresh_token})
            result = self._fetch_json("/api/auth/refresh", post_data=post_data)
            if result.get("code") == 0 and result.get("data"):
                d = result["data"]
                self.token = d.get("access_token", self.token)
                new_rt = d.get("refresh_token", "")
                if new_rt:
                    self.refresh_token = new_rt
                expires_in = d.get("expires_in", 7200)
                self._token_expire = time.time() + expires_in - 300
                self._auth_failed = False
                self._update_auth_header()
                return True
        except Exception:
            pass
                            
        if self._phone and self._password:
            return self._do_login()
        self._auth_failed = True
        return False

    def _ensure_token(self):
        if not self.token:
            return False
        if time.time() >= self._token_expire:
            return self._do_refresh()
        return True

    def _update_auth_header(self):
        if self.token:
            self.headers["Authorization"] = "Bearer " + self.token
        elif "Authorization" in self.headers:
            del self.headers["Authorization"]

                                 

    def _gen_device_id(self):
        return "dev_" + uuid.uuid4().hex[:12]

    def _rotate_device(self):
        self._device_id = self._gen_device_id()
        self.headers = {
            "User-Agent": self.ua,
            "Accept": "application/json, text/plain, */*",
            "Accept-Encoding": "gzip, deflate",
            "X-Device-Type": "web",
            "X-Device-ID": self._device_id,
            "X-Device-Name": "Linux",
            "X-Device-Model": "Chrome",
        }
        if self.token:
            self.headers["Authorization"] = "Bearer " + self.token

                    

    def _follow_redirect(self, url, headers=None):
        try:
            r = requests.get(url, headers=headers or {"User-Agent": self.ua, "Accept-Encoding": "gzip, deflate"}, timeout=8, allow_redirects=False)
            final = getattr(r, "url", None)
            if final and final != url:
                return final
            loc = getattr(r, "headers", {})
            if hasattr(loc, "get"):
                loc_url = loc.get("Location", "") or loc.get("location", "")
                if loc_url:
                    return loc_url
        except Exception:
            pass
        return url

    def _fetch_json(self, path, params=None, post_data=None):
        if time.time() < getattr(self, '_dead_until', 0):
            return {}
        url = self.base_url + path
        if params:
            url += "?" + urllib.parse.urlencode(params)
        headers = dict(self.headers)
        headers["Accept-Encoding"] = "gzip, deflate"
        try:
            if post_data is not None:
                headers["Content-Type"] = "application/json"
                r = requests.post(url, headers=headers, data=post_data, timeout=8)
            else:
                r = requests.get(url, headers=headers, timeout=8)
            r.encoding = 'utf-8'
            data = json.loads(r.text)
            return data if isinstance(data, dict) else {}
        except Exception:
            self._dead_until = time.time() + 60
            return {}

    def _make_card(self, item):
        if not item.get("vod_id"):
            return None
        return {
            "vod_id": str(item["vod_id"]),
            "vod_name": str(item.get("vod_name") or ""),
            "vod_pic": str(item.get("vod_pic") or ""),
            "vod_remarks": str(item.get("vod_remarks") or ""),
        }

    def _clean_text(self, text):
        if not text:
            return ""
        text = re.sub(r'<br\s*/?>', '\n', text)
        text = re.sub(r'<[^>]+>', '', text)
        text = text.replace('&nbsp;', ' ')
        text = text.replace('&amp;', '&')
        text = text.replace('&lt;', '<')
        text = text.replace('&gt;', '>')
        return text.strip()

    def _build_filters(self, c):
        f = []

                                   
        ext_str = c.get("type_extend", "")
        class_list = []
        if ext_str:
            try:
                ext_data = json.loads(ext_str)
                class_list = ext_data.get("class", [])
            except Exception:
                pass

        if class_list:
            vals = [{"n": "\u5168\u90e8", "v": ""}]
            for v in class_list:
                vals.append({"n": v, "v": v})
            f.append({"key": "class", "name": "\u7c7b\u578b", "value": vals})

            
        f.append({"key": "area", "name": "\u5730\u533a",
                   "value": [dict(x) for x in AREAS]})

                   
        current_year = datetime.datetime.now().year
        years = [{"n": "\u5168\u90e8", "v": ""}]
        for y in range(current_year, current_year - 12, -1):
            years.append({"n": str(y), "v": str(y)})
        f.append({"key": "year", "name": "\u5e74\u4efd", "value": years})

            
        f.append({"key": "by", "name": "\u6392\u5e8f",
                   "value": [dict(x) for x in SORTS]})

        return f

                      

    def homeContent(self, filter=False):
        result = {}

              
        cats = self._fetch_json("/api/categories")
        classes = []
        filters = {}

        if cats.get("code") == 0 and cats.get("data"):
            for c in cats["data"]:
                type_id = c.get("type_id")
                type_name = c.get("type_name", "")
                if not type_id or not type_name:
                    continue
                classes.append({"type_id": str(type_id), "type_name": type_name})
                if filter:
                    fl = self._build_filters(c)
                    if fl:
                        filters[str(type_id)] = fl

                   
        classes.append({"type_id": LIVE_TID, "type_name": "\u76f4\u64ad"})
        if filter:
            filters[LIVE_TID] = [{
                "key": "category",
                "name": "\u5206\u7c7b",
                "value": [dict(x) for x in LIVE_CATEGORIES],
            }]

        result["class"] = classes
        if filter:
            result["filters"] = filters

              
        home = self._fetch_json("/api/home/sections")
        if home.get("code") == 0 and home.get("data"):
            list_data = []
            seen = set()
            for section in home["data"]:
                for item in section.get("items", []):
                    vod = self._make_card(item)
                    if vod and vod["vod_id"] not in seen:
                        seen.add(vod["vod_id"])
                        list_data.append(vod)
            result["list"] = list_data
        else:
            result["list"] = []
        self._home_list = result["list"]
        return result

    def homeVideoContent(self):
        if getattr(self, '_home_list', None):
            return {"list": self._home_list}
        return {"list": self.homeContent(False).get("list", [])}

    def getName(self):
        return "星影4K"

    def isVideoFormat(self, url):
        return bool(url) and any(x in str(url).lower() for x in (".m3u8", ".mp4", ".flv"))

    def manualVideoCheck(self):
        return False

    def categoryContent(self, tid, pg, filter=False, extend=None):
        result = {"list": [], "page": 1, "pagecount": 1, "limit": 20, "total": 0}

        page = int(pg) if pg else 1

                           
        if extend and isinstance(extend, str):
            try:
                extend = json.loads(extend)
            except Exception:
                extend = {}
        if not extend:
            extend = {}

                                       
        if str(tid) == LIVE_TID:
            data = self._fetch_json("/api/live/channels")
            list_data = []
            seen = set()
            if data.get("code") == 0 and data.get("data"):
                channels = data["data"]
                cat_filter = extend.get("category", "")
                for ch in channels:
                    if cat_filter and ch.get("category", "") != cat_filter:
                        continue
                    cid = ch.get("id")
                    if not cid or str(cid) in seen:
                        continue
                    seen.add(str(cid))
                    list_data.append({
                        "vod_id": "live_" + str(cid),
                        "vod_name": ch.get("name", ""),
                        "vod_pic": ch.get("logo", ""),
                        "vod_remarks": "\u76f4\u64ad",
                    })
            total = len(list_data)
            start = (page - 1) * 20
            end = start + 20
            result["list"] = list_data[start:end]
            result["page"] = page
            result["pagecount"] = (total + 19) // 20 if total else 1
            result["limit"] = 20
            result["total"] = total
            return result

        params = {"t": tid, "page": page, "limit": 20}

        for key in ("class", "area", "year", "by"):
            val = extend.get(key, "")
            if val:
                params[key] = val

        data = self._fetch_json("/api/videos", params=params)

        if data.get("code") == 0 and data.get("data"):
            d = data["data"]
            list_data = []
            seen = set()
            for item in d.get("list", []):
                vod = self._make_card(item)
                if vod and vod["vod_id"] not in seen:
                    seen.add(vod["vod_id"])
                    list_data.append(vod)

            total = d.get("total", 0)
            result["list"] = list_data
            result["page"] = page
            result["pagecount"] = (total + 19) // 20 if total else 1
            result["limit"] = 20
            result["total"] = total

        return result

    def detailContent(self, ids):
        vod_id = ids[0] if isinstance(ids, list) else ids

                                       
        vid = str(vod_id)
        if vid.startswith("live_"):
            return self._live_detail(vid[5:])

        data = self._fetch_json("/api/videos/" + vid)

        if data.get("code") != 0 or not data.get("data"):
            return {"list": []}

        d = data["data"]

        vod = {
            "vod_id": str(d.get("vod_id", "")),
            "vod_name": d.get("vod_name", ""),
            "vod_pic": d.get("vod_pic", ""),
            "type_name": d.get("type_name", ""),
            "vod_year": str(d.get("vod_year", "")),
            "vod_area": d.get("vod_area", ""),
            "vod_class": d.get("vod_class", ""),
            "vod_remarks": d.get("vod_remarks", ""),
            "vod_actor": d.get("vod_actor", ""),
            "vod_director": d.get("vod_director", ""),
            "vod_content": self._clean_text(d.get("vod_content", "")),
        }

                                                              
        play_list = d.get("play_list", [])

                    
        play_list.sort(key=lambda s: SOURCE_PRIORITY.get(s.get("from", ""), 99))

        play_from_list = []
        play_url_list = []

        if play_list:
            for source in play_list:
                from_id = source.get("from", "")
                source_name = SOURCE_NAMES.get(from_id, from_id)
                episodes = source.get("episodes", [])

                ep_parts = []
                for i, ep in enumerate(episodes):
                    ep_name = ep.get("name", "") or ("\u7b2c" + str(i + 1) + "\u96c6")
                    ep_url = ep.get("url", "")
                    ep_parts.append(ep_name + "$" + ep_url)

                if ep_parts:
                    play_from_list.append(source_name)
                    play_url_list.append("#".join(ep_parts))
        else:
            pf = d.get("vod_play_from", "")
            pu = d.get("vod_play_url", "")
            if pf and pu:
                from_list = pf.split("$$$")
                url_list = pu.split("$$$")
                for i in range(min(len(from_list), len(url_list))):
                    fid = from_list[i]
                    name = SOURCE_NAMES.get(fid, fid)
                    play_from_list.append(name)
                    play_url_list.append(url_list[i])

        vod["vod_play_from"] = "$$$".join(play_from_list)
        vod["vod_play_url"] = "$$$".join(play_url_list)

        return {"list": [vod]}

    def _live_detail(self, channel_id):
        data = self._fetch_json("/api/live/channels/" + str(channel_id))
        if data.get("code") != 0 or not data.get("data"):
            return {"list": []}
        d = data["data"]

        vod = {
            "vod_id": "live_" + str(d.get("id", channel_id)),
            "vod_name": d.get("name", ""),
            "vod_pic": d.get("logo", ""),
            "type_name": "\u76f4\u64ad",
            "vod_remarks": "\u76f4\u64ad",
            "vod_area": d.get("category", ""),
        }

        sources = d.get("sources", [])
        sources.sort(key=lambda s: s.get("priority", 0), reverse=True)

        play_from_list = []
        play_url_list = []
        for i, src in enumerate(sources):
            src_url = src.get("url", "")
            if not src_url:
                continue
            src_name = "\u7ebf\u8def" + str(i + 1) if not src.get("quality") else src.get("quality")
            play_from_list.append(src_name)
            play_url_list.append("\u76f4\u64ad$" + src_url)

        if not play_from_list:
            play_from_list = ["\u76f4\u64ad"]
            play_url_list = ["\u76f4\u64ad$"]

        vod["vod_play_from"] = "$$$".join(play_from_list)
        vod["vod_play_url"] = "$$$".join(play_url_list)
        return {"list": [vod]}

    def searchContent(self, key, quick, pg=1):
        result = {"list": [], "page": 1, "pagecount": 1, "limit": 20, "total": 0}
        try:
            page = max(int(pg), 1)
        except Exception:
            page = 1
        result["page"] = page

        data = self._fetch_json("/api/search", params={
            "wd": key, "page": page, "limit": 20
        })

        if data.get("code") == 0 and data.get("data"):
            d = data["data"]
            list_data = []
            seen = set()
            for item in d.get("list", []):
                vod = self._make_card(item)
                if vod and vod["vod_id"] not in seen:
                    seen.add(vod["vod_id"])
                    list_data.append(vod)
            result["list"] = list_data

        return result

    def searchContentPage(self, key, quick, pg=1):
        return self.searchContent(key, quick, pg)

    def playerContent(self, flag, id, vipFlags):
        id = str(id or "")
        flag = str(flag or "")
        play_header = json.dumps({
            "User-Agent": self.ua,
            "Accept-Encoding": "gzip, deflate",
            "Referer": self.base_url,
        })

                          
        if id.startswith("http"):
            needs_sniff = any(domain in id for domain in SNIFF_DOMAINS)
            if needs_sniff:
                return {
                    "parse": 1,
                    "url": id,
                    "header": play_header,
                }
                                            
            final_url = self._follow_redirect(id, json.loads(play_header))
            return {
                "parse": 0,
                "url": final_url,
                "header": play_header,
            }

                                                       
        from_id = ""
        if "_" in id:
            from_id = id.split("_", 1)[0]
        else:
                               
            for k, v in SOURCE_NAMES.items():
                if v == flag:
                    from_id = k
                    break
            if not from_id:
                from_id = flag

        post_data = json.dumps({"url": id, "from": from_id})

                                                      
                                    
        if self.token:
            self._ensure_token()

        result = self._fetch_json("/api/parse", post_data=post_data)

                                                 
        if result.get("code") in (40110, 401) and self.token:
            self._do_refresh()
            result = self._fetch_json("/api/parse", post_data=post_data)

                                
        if result.get("code") in (40110, 401, 40311) and self.token:
            self.token = ""
            self._update_auth_header()
            result = self._fetch_json("/api/parse", post_data=post_data)

                                               
        if result.get("code") == 40311 and not self.token:
            self._rotate_device()
            result = self._fetch_json("/api/parse", post_data=post_data)

                                     
        if result.get("code") == 40110 and not self.token:
            self._rotate_device()
            result = self._fetch_json("/api/parse", post_data=post_data)

        if result.get("code") == 0 and result.get("data"):
            d = result["data"]
            play_url = d.get("url", "")
            player_type = d.get("player_type", 0)

                                         
            remaining = d.get("guest_remaining")
            if remaining is not None and remaining <= 0 and not self.token:
                self._rotate_device()

            if play_url:
                                                  
                                                 
                if player_type == 0:
                    play_url = self._follow_redirect(play_url, json.loads(play_header))
                return {
                    "parse": player_type,
                    "url": play_url,
                    "header": play_header,
                }

                  
        return {
            "parse": 1,
            "url": id,
            "header": play_header,
        }

    def localProxy(self, param):
        return [200, "text/plain", "", {}]

                      
