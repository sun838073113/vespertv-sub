import base64
import json
import re
import sys
import requests
from Crypto.Cipher import AES
from Crypto.Util.Padding import pad
from pyquery import PyQuery as pq
sys.path.append('..')
from base.spider import Spider

FALLBACK_HOST = "https://api.themoviedb.org/3"
FALLBACK_TOKEN = "eyJhbGciOiJIUzI1NiJ9.eyJhdWQiOiJhZDFhYmJjMmM4YjhkY2I2NzJiYzI1Y2M3ZDcxYzVhOCIsIm5iZiI6MTczNzUxMTI4MC4wOCwic3ViIjoiNjc5MDUxNzA1NTBlNmZjM2NkZGZlOThiIiwic2NvcGVzIjpbImFwaV9yZWFkIl0sInZlcnNpb24iOjF9.fmGzxmyxA-r74R_1_wo-sPHtfOn3zyGQqzPxr3NUIII"


class Spider(Spider):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/136.0.7103.48 Safari/537.36", "Accept-Encoding": "gzip, deflate", "origin": "https://nunflix.link", "referer": "https://nunflix.link/"}
    jx = "https://111movies.com"

    def init(self, extend=""):
        self.chost, self.token = self.gettoken() or (FALLBACK_HOST, FALLBACK_TOKEN)
        self.phost = "https://wsrv.nl?url=https://image.tmdb.org/t/p/w500"
        self.headers = dict(self.headers)
        self.headers["authorization"] = "Bearer " + self.token

    def getName(self):
        return "涩琪"

    def isVideoFormat(self, url):
        return bool(re.search(r"\.(m3u8|mp4)(\?|$)", url or "", re.I))

    def manualVideoCheck(self):
        return False

    def destroy(self):
        pass

    def _get(self, url, params=None, headers=None):
        return requests.get(url, params=params, headers=headers or self.headers, timeout=10)

    def _json(self, url, params=None):
        try:
            return self._get(url, params=params).json()
        except Exception:
            return {}

    def homeContent(self, filter):
        result = {"class": [{"type_name": "电影", "type_id": "movie"}, {"type_name": "剧集", "type_id": "tv"}], "filters": {}}
        result["list"] = self.homeVideoContent().get("list", [])
        return result

    def homeVideoContent(self):
        data = self._json(self.chost + "/trending/all/week")
        return {"list": self.getlist(data.get("results") or [])}

    def categoryContent(self, tid, pg, filter, extend):
        data = self._json(self.chost + "/discover/" + str(tid), params={"page": pg})
        return {"list": self.getlist(data.get("results") or [], tid), "page": pg, "pagecount": 9999, "limit": 90, "total": 999999}

    def detailContent(self, ids):
        v = self._json(self.chost + ids[0])
        if "movie" in ids[0]:
            play = str(v.get("title") or v.get("name") or "播放") + "$" + ids[0]
        else:
            seasons = v.get("seasons") or []
            play = "#".join([str(i.get("name") or "季") + "$" + ids[0] + "/" + str(i.get("season_number")) + "/1" for i in seasons]) or ("播放$" + ids[0] + "/1/1")
        pic = v.get("backdrop_path") or v.get("poster_path") or ""
        vod = {"vod_id": ids[0], "vod_name": v.get("title") or v.get("name") or "", "vod_pic": (self.phost + pic) if pic else "", "vod_year": v.get("release_date") or v.get("last_air_date") or "", "vod_area": v.get("original_language") or "", "vod_remarks": v.get("tagline") or "", "vod_content": v.get("overview") or "", "vod_play_from": "默认", "vod_play_url": play}
        return {"list": [vod]}

    def searchContent(self, key, quick, pg="1"):
        data = self._json(self.chost + "/search/multi", params={"query": key, "page": pg})
        return {"list": self.getlist(data.get("results") or []), "page": pg}

    def playerContent(self, flag, id, vipFlags):
        try:
            data = self._get(self.jx + id).text
            jstr = json.loads(pq(data)("#__NEXT_DATA__").text())
            url = self.encrypt_data(jstr["props"]["pageProps"].get("data"))
            if url:
                return {"parse": 0, "url": url, "header": self.jxh()}
        except Exception:
            pass
        return {"parse": 1, "url": self.jx + id, "header": self.jxh()}

    def getlist(self, data, tid=""):
        videos = []
        for i in data:
            media = tid or i.get("media_type")
            if media not in ("movie", "tv") or not i.get("id"):
                continue
            pic = i.get("backdrop_path") or i.get("poster_path") or ""
            videos.append({"vod_id": "/" + media + "/" + str(i.get("id")), "vod_name": i.get("title") or i.get("name") or "", "vod_pic": (self.phost + pic) if pic else "", "vod_remarks": "%.2f" % float(i.get("popularity") or 0)})
        return videos

    def encrypt_data(self, data_str):
        if not data_str:
            return ""
        key = bytes([1, 157, 45, 74, 228, 243, 24, 124, 194, 12, 184, 70, 3, 93, 102, 187, 254, 72, 230, 97, 57, 129, 254, 216, 223, 113, 82, 42, 62, 208, 244, 63])
        iv = bytes([147, 233, 144, 118, 246, 33, 110, 119, 13, 209, 140, 42, 32, 186, 47, 89])
        xkey = bytes([238, 123, 35, 56, 43, 184, 57, 233, 233, 41])
        cipher = AES.new(key, AES.MODE_CBC, iv)
        encrypted_data = cipher.encrypt(pad(data_str.encode(), AES.block_size))
        hex_data = encrypted_data.hex()
        result = ""
        for i in range(len(hex_data)):
            result += chr(ord(hex_data[i]) ^ xkey[i % len(xkey)])
        base64_result = base64.b64encode(result.encode("utf-8")).decode("ascii").replace("+", "-").replace("/", "_").replace("=", "")
        source_chars = "abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789-_"
        target_chars = "PpowE6rtqQ9OxFNzg_vLTJmHKi07j45fXubCVecGURsaS1ny8lBWdAD2ZkM3-YhI"
        char_map = {source_chars[i]: target_chars[i] for i in range(len(source_chars))}
        final_result = "".join([char_map.get(c, c) for c in base64_result])
        return self.geturl(final_result)

    def geturl(self, txt):
        try:
            data = requests.post(self.jx + "/rijevra/" + txt + "/sr", headers=self.jxh(), timeout=10).json()
        except Exception:
            return ""
        urls = []
        for i in data:
            if hasattr(self, "getProxyUrl"):
                try:
                    urls.extend([i["name"], self.getProxyUrl() + "&dddd=" + i["data"]])
                    continue
                except Exception:
                    pass
            urls.extend([i.get("name", ""), i.get("data", "")])
        return urls

    def localProxy(self, param):
        try:
            data = requests.post(self.jx + "/rijevra/" + str(param.get("dddd")), headers=self.jxh(), timeout=10).json()
            return [302, "application/vnd.apple.mpegurl", None, {"Location": data["url"]}]
        except Exception:
            return ""

    def liveContent(self, url):
        return {}

    def jxh(self):
        header = dict(self.headers)
        header.update({"referer": self.jx + "/", "origin": self.jx, "content-type": "text/plain"})
        header.pop("authorization", None)
        return header

    def gettoken(self):
        for host in ["https://nunflix.link", "https://nunflix.org"]:
            try:
                data = requests.get(host + "/explore/movie", headers=self.headers, timeout=8).text
                mod = pq(data)('script[type="module"]').attr("src")
                if not mod:
                    continue
                murl = mod if mod.startswith("http") else host + mod
                mdd = requests.get(murl, headers=self.headers, timeout=8).text
                ane = re.search(r'Ane\s*=\s*"([^"]+)"', mdd)
                xne = re.search(r'xne\s*=\s*"([^"]+)"', mdd)
                if ane and xne:
                    return ane.group(1).strip(), xne.group(1).strip()
            except Exception:
                continue
        return None
