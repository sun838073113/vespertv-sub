import sys
import re
import json
import base64
import urllib.parse

sys.path.append("..")
try:
    from base.spider import Spider
except ImportError:
    import requests as _rq
    class Spider:
        def fetch(self, url, headers=None, **kw):
            timeout = kw.pop("timeout", 10)
            r = _rq.get(url, headers=headers, timeout=timeout, verify=False, **kw)
            r.encoding = "utf-8"
            return r

class Spider(Spider):
    host = "https://www.jciyuan.com"
    site_url = "https://www.jciyuan.com"
    api_url = "https://www.jciyuan.com/api.php/provide/vod/"

    categories = [
        ("日本动漫", "20"),
        ("国产动漫", "21"),
        ("欧美动漫", "22"),
        ("剧场版", "26"),
    ]

    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://www.jciyuan.com/",
        "Accept": "application/json, text/plain, */*",
        "Accept-Encoding": "gzip, deflate",
    }

    play_headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                      "AppleWebKit/537.36 (KHTML, like Gecko) "
                      "Chrome/120.0.0.0 Safari/537.36",
        "Referer": "https://www.jciyuan.com/",
        "Accept-Encoding": "gzip, deflate",
    }

    AD_MIN_GROUP = 3
    AD_MAX_DURATION = 2.0

    PROXY_PREFIX = "http://127.0.0.1:9978/proxy?do=py&url="

    def getName(self):
        return "囧次元"

    def e64(self, text):
        return base64.b64encode(text.encode("utf-8")).decode("utf-8")

    def d64(self, text):
        return base64.b64decode(text.encode("utf-8")).decode("utf-8")

    def _fetch_api(self, params):
        try:
            url = self.api_url + "?" + params
            resp = self.fetch(url, headers=self.headers, timeout=10)
            if resp:
                return resp.json()
        except Exception as e:
            print(f"[囧次元] API请求异常: {e} params={params}")
        return None

    def _build_vod_item(self, raw):
        return {
            "vod_id": str(raw.get("vod_id", "")),
            "vod_name": raw.get("vod_name", ""),
            "vod_pic": raw.get("vod_pic", ""),
            "vod_remarks": raw.get("vod_remarks", ""),
        }

    def _build_full_vod(self, raw):
        item = self._build_vod_item(raw)
        item.update({
            "vod_year": raw.get("vod_year", ""),
            "vod_area": raw.get("vod_area", ""),
            "vod_actor": raw.get("vod_actor", ""),
            "vod_director": raw.get("vod_director", ""),
            "vod_class": raw.get("vod_class", ""),
            "vod_score": raw.get("vod_score", ""),
            "vod_content": self._clean_html(raw.get("vod_content", "")),
        })
        return item

    @staticmethod
    def _clean_html(text):
        if not text:
            return ""
        return re.sub(r"<[^>]+>", "", text).strip()

    @staticmethod
    def _is_direct_url(url):
        if not url:
            return False
        return url.startswith("http") and bool(re.search(r"\.(m3u8|mp4|flv|ts)", url, re.IGNORECASE))

    def _filter_play_lines(self, play_from, play_url):
        from_parts = play_from.split("$$$") if play_from else []
        url_parts = play_url.split("$$$") if play_url else []

        while len(url_parts) < len(from_parts):
            url_parts.append("")

        direct_lines = []
        encrypted_lines = []

        for i, (lf, lu) in enumerate(zip(from_parts, url_parts)):
            if not lu:
                continue
            episodes = lu.split("#")
            has_direct = False
            for ep in episodes:
                if "$" in ep:
                    _, ep_url = ep.split("$", 1)
                    if self._is_direct_url(ep_url):
                        has_direct = True
                        break

            if has_direct:
                direct_lines.append((lf, lu))
            else:
                encrypted_lines.append((lf, lu))

        keep_lines = direct_lines if direct_lines else (direct_lines + encrypted_lines)

        new_from = "$$$".join(lf for lf, _ in keep_lines)
        new_url = "$$$".join(lu for _, lu in keep_lines)

        return new_from, new_url

    def _filter_ad_segments(self, m3u8_text):
        lines = m3u8_text.strip().split("\n")

        segments = []
        i = 0
        while i < len(lines):
            line = lines[i].strip()
            if line.startswith("#EXTINF"):
                dur = 0
                try:
                    dur = float(line.split(":")[1].rstrip(","))
                except (ValueError, IndexError):
                    pass
                if i + 1 < len(lines):
                    url_line = lines[i + 1].strip()
                    segments.append({
                        "extinf": line,
                        "url": url_line,
                        "dur": dur,
                        "idx": i,
                    })
                i += 2
            else:
                i += 1

        if not segments:
            return m3u8_text

        to_remove = set()
        short_streak = []

        for seg in segments:
            if seg["dur"] < self.AD_MAX_DURATION:
                short_streak.append(seg)
            else:
                if len(short_streak) >= self.AD_MIN_GROUP:
                    for s in short_streak:
                        to_remove.add(s["idx"])
                short_streak = []

        if len(short_streak) >= self.AD_MIN_GROUP:
            for s in short_streak:
                to_remove.add(s["idx"])

        if not to_remove:
            return m3u8_text

        result_lines = []
        skip_next = False
        for i, line in enumerate(lines):
            if i in to_remove:
                skip_next = True
                continue
            if skip_next:
                skip_next = False
                continue
            result_lines.append(line)

        print(f"[囧次元] 广告过滤: 移除 {len(to_remove)} 个广告分片 (共 {len(segments)} 个分片, 广告占 {100*len(to_remove)/len(segments):.0f}%)")
        return "\n".join(result_lines)

    @staticmethod
    def _fix_relative_url(base, scheme, netloc, path, rel_url):
        if rel_url.startswith("http"):
            return rel_url
        if rel_url.startswith("/"):
            return scheme + "://" + netloc + rel_url
        parent = path.rsplit("/", 1)[0]
        return scheme + "://" + netloc + parent + "/" + rel_url

    def _build_proxy_url(self, original_url):
        return self.PROXY_PREFIX + self.e64(original_url)

    def init(self, extend=""):
        self.extend = extend or ""
        return self

    def isVideoFormat(self, url=None):
        return bool(re.search(r"\.(m3u8|mp4|flv|mkv|ts)(\?|$)", str(url or ""), re.I))

    def manualVideoCheck(self):
        return False

    def action(self, action=None):
        return None

    def destroy(self):
        return None

    def homeContent(self, filter=True):
        result = {"class": [], "list": []}

        for name, tid in self.categories:
            result["class"].append({"type_id": tid, "type_name": name})

        try:
            data = self._fetch_api("ac=detail&pg=1")
            if data and data.get("code") == 1:
                for raw in data.get("list", [])[:20]:
                    result["list"].append(self._build_vod_item(raw))
        except Exception as e:
            print(f"[囧次元] 首页异常: {e}")

        return result

    def homeVideoContent(self):
        try:
            data = self._fetch_api("ac=detail&pg=1")
            if data and data.get("code") == 1:
                return {"list": [self._build_vod_item(r) for r in data.get("list", [])[:20]]}
        except Exception:
            pass
        return {"list": []}

    def categoryContent(self, tid="", pg=1, filter=False, extend=None):
        try:
            page = int(pg) if pg else 1
        except (ValueError, TypeError):
            page = 1

        result = {
            "list": [],
            "page": page,
            "pagecount": 0,
            "limit": 21,
            "total": 0,
        }

        try:
            data = self._fetch_api("ac=detail&pg=%d&t=%s" % (page, tid))
            if data and data.get("code") == 1:
                result["pagecount"] = data.get("pagecount", 0)
                result["total"] = data.get("total", 0)
                result["limit"] = data.get("limit", 21)
                for raw in data.get("list", []):
                    result["list"].append(self._build_vod_item(raw))
        except Exception as e:
            print(f"[囧次元] 分类异常 tid={tid} pg={page}: {e}")

        return result

    def detailContent(self, ids=None):
        result = []

        try:
            vod_id = ids[0] if isinstance(ids, list) and ids else str(ids or "")
            data = self._fetch_api("ac=detail&ids=%s" % vod_id)
            if not data or data.get("code") != 1:
                return {"list": []}

            vod_list = data.get("list", [])
            if not vod_list:
                return {"list": []}

            raw = vod_list[0]
            item = self._build_full_vod(raw)

            play_from = raw.get("vod_play_from", "")
            play_url = raw.get("vod_play_url", "")

            new_from, new_url = self._filter_play_lines(play_from, play_url)

            item["vod_play_from"] = new_from
            item["vod_play_url"] = new_url

            result.append(item)

        except Exception as e:
            print(f"[囧次元] 详情异常 ids={ids}: {e}")

        return {"list": result}

    def searchContent(self, key="", quick=False, pg="1"):
        result = {"list": [], "page": 1, "pagecount": 0, "limit": 21, "total": 0}

        if not key:
            return result

        try:
            page = int(pg) if pg else 1
        except (ValueError, TypeError):
            page = 1

        try:
            wd = urllib.parse.quote(key)
            data = self._fetch_api("ac=detail&wd=%s&pg=%d" % (wd, page))
            if data and data.get("code") == 1:
                result["page"] = page
                result["pagecount"] = data.get("pagecount", 0)
                result["total"] = data.get("total", 0)
                for raw in data.get("list", []):
                    result["list"].append(self._build_vod_item(raw))
        except Exception as e:
            print(f"[囧次元] 搜索异常 key={key}: {e}")

        return result

    def playerContent(self, flag="", id="", vipFlags=None):
        try:
            if self._is_direct_url(id):
                proxy_url = self._build_proxy_url(id)
                return {
                    "parse": 0,
                    "url": proxy_url,
                    "header": dict(self.play_headers),
                }

            if id.startswith("http"):
                return {
                    "parse": 1,
                    "url": id,
                    "header": dict(self.headers),
                }

            return {
                "parse": 1,
                "url": id,
                "header": dict(self.play_headers),
            }

        except Exception as e:
            print(f"[囧次元] 播放解析异常 flag={flag} id={id}: {e}")
            return {"parse": 1, "url": id, "header": ""}

    def localProxy(self, param=None):
        try:
            raw_url = param.get("url", "") if isinstance(param, dict) else str(param)

            url = None
            try:
                url = self.d64(raw_url)
                if not url.startswith("http"):
                    url = None
            except Exception:
                pass

            if not url:
                url = urllib.parse.unquote(raw_url)

            if not url or not url.startswith("http"):
                return [200, "text/plain", ""]

            resp = self.fetch(url, headers=self.play_headers, timeout=10)
            if not resp:
                return [200, "text/plain", ""]

            data = resp.text

            data = self._filter_ad_segments(data)

            parsed = urllib.parse.urlparse(url)
            scheme = parsed.scheme
            netloc = parsed.netloc
            base = "%s://%s" % (scheme, netloc)
            path = parsed.path

            lines = data.strip().split("\n")
            for idx, line in enumerate(lines):
                stripped = line.strip()
                if not stripped:
                    continue

                if stripped.startswith("#EXT-X-KEY") and 'URI="' in stripped:
                    uri_match = re.search(r'URI="([^"]+)"', stripped)
                    if uri_match:
                        uri = uri_match.group(1)
                        if not uri.startswith("http"):
                            full_uri = self._fix_relative_url(base, scheme, netloc, path, uri)
                            lines[idx] = stripped.replace('URI="%s"' % uri, 'URI="%s"' % full_uri)
                    continue

                if stripped.startswith("#"):
                    continue

                if not stripped.startswith("http"):
                    lines[idx] = self._fix_relative_url(base, scheme, netloc, path, stripped)

            return [200, "application/vnd.apple.mpegurl", "\n".join(lines)]

        except Exception as e:
            print(f"[囧次元] localProxy异常: {e}")
            return [200, "text/plain", ""]
