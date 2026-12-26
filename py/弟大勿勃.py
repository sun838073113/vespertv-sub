
import json
import re
import urllib.parse
from base.spider import Spider as BaseSpider

class Spider(BaseSpider):
    def __init__(self):
        self.extend = ""
        self.host = "https://bjg.ddwb3.fit"
        self._cached_host = self.host
        
        self.classes = [
            {"type_id": "20", "type_name": "美女写真"},
            {"type_id": "21", "type_name": "国产精品"},
            {"type_id": "22", "type_name": "无码专区"},
            {"type_id": "23", "type_name": "中文字幕"},
            {"type_id": "24", "type_name": "强奸乱伦"},
            {"type_id": "25", "type_name": "人妻熟女"},
            {"type_id": "26", "type_name": "亚洲情色"},
            {"type_id": "27", "type_name": "制服丝袜"},
            {"type_id": "28", "type_name": "SM捆绑"},
            {"type_id": "29", "type_name": "自淫系列"},
            {"type_id": "30", "type_name": "三级伦理"},
        ]
        
        self.filters = {
            "20": [],
            "21": [],
            "22": [],
            "23": [],
            "24": [],
            "25": [],
            "26": [],
            "27": [],
            "28": [],
            "29": [],
            "30": [],
        }
        
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Referer": self.host + "/cn/home/web/",
            "Accept-Encoding": "gzip, deflate",
        }

    def getName(self):
        return "弟大勿勃"

    def getDependence(self):
        return []

    def init(self, extend=""):
        self.extend = extend or ""

    def homeContent(self, filter):
        return {"class": self.classes, "filters": self.filters if filter else {}, "list": self.homeVideoContent().get("list", [])}

    def getHomeContent(self, filter):
        return self.homeContent(filter)

    def homeVideoContent(self):
        url = self.host + "/cn/home/web/"
        try:
            html = self.fetch(url, headers=self.headers, timeout=10).text
        except:
            return {"list": []}
        
        items = []
        pattern = r'<li class="fed-list-item[^"]*">.*?<a class="fed-list-pics[^"]*" href="([^"]+)"[^>]*data-original="([^"]+)"[^>]*>.*?<span class="fed-list-score[^"]*">([^<]*)</span>.*?</a>.*?<a class="fed-list-title[^"]*" href="[^"]*" target="[^"]*">([^<]*)</a>'
        matches = re.findall(pattern, html, re.DOTALL)
        for match in matches[:20]:
            href, pic, score, title = match
            if not href or not title:
                continue
            vod_id = self._extract_vod_id(href)
            items.append({
                "vod_id": str(vod_id),
                "vod_name": title.strip(),
                "vod_pic": pic,
                "vod_remarks": score.strip() + "分" if score else "",
            })
        
        return {"list": items}

    def _extract_vod_id(self, url):
        m = re.search(r'/id/(\d+)/', url)
        return m.group(1) if m else "0"

    def categoryContent(self, tid, pg, filter, extend):
        page = pg or "1"
        url = f"{self.host}/cn/home/web/index.php/vod/type/id/{tid}/page/{page}.html"
        try:
            html = self.fetch(url, headers=self.headers, timeout=10).text
        except:
            return {"list": [], "page": int(page), "pagecount": 1, "limit": 20, "total": 0}
        
        items = []
        for li in re.findall(r'<li class="fed-list-item[^"]*">.*?</li>', html, re.DOTALL):
            href_m = re.search(r'<a class="fed-list-pics[^"]*" href="([^"]+)"', li)
            pic_m = re.search(r'data-original="([^"]+)"', li)
            score_m = re.search(r'<span class="fed-list-score[^"]*">([^<]+)</span>', li)
            title_m = re.search(r'<a class="fed-list-title[^"]*" href="[^"]*"[^>]*>([^<]+)</a>', li)
            desc_m = re.search(r'<span class="fed-list-desc[^"]*">([^<]+)</span>', li)
            
            if href_m and title_m:
                href = href_m.group(1)
                pic = pic_m.group(1) if pic_m else ""
                score = score_m.group(1) if score_m else ""
                title = title_m.group(1).strip()
                desc = desc_m.group(1).strip() if desc_m else ""
                vod_id_match = re.search(r'/id/(\d+)/', href)
                vod_id = vod_id_match.group(1) if vod_id_match else "0"
                items.append({
                    "vod_id": str(vod_id),
                    "vod_name": title,
                    "vod_pic": pic,
                    "vod_remarks": desc or (score + "分") if score else "",
                })
        
        total = 0
        total_match = re.search(r'共&nbsp;(\d+)&nbsp;个影片', html)
        if total_match:
            total = int(total_match.group(1))
        else:
            page_match = re.search(r'<a[^>]*>(\d+)</a>\s*<a[^>]*>[^<]*尾页', html)
            if page_match:
                total_pages = int(page_match.group(1))
                total = total_pages * 20
            else:
                nums = re.findall(r'<a[^>]*>(\d+)</a>', html)
                if nums:
                    total = int(nums[-1]) * 20
        
        pagecount = 1
        if total > 0:
            pagecount = (total + 19) // 20
        if pagecount < 1:
            pagecount = 1
        
        return {
            "list": items,
            "page": int(page),
            "pagecount": pagecount,
            "limit": 20,
            "total": total,
        }
    def detailContent(self, ids):
        vod_id = str(ids[0])
        url = f"{self.host}/cn/home/web/index.php/vod/play/id/{vod_id}/sid/1/nid/1.html"
        try:
            html = self.fetch(url, headers=self.headers, timeout=10).text
        except:
            return {"list": []}
        
        title = ""
        title_m = re.search(r'<h3[^>]*>.*?<a[^>]*>([^<]+)</a>', html)
        if title_m:
            title = title_m.group(1).strip()
        
        pic = ""
        pic_m = re.search(r'<a class="fed-list-pics[^"]*" href="[^"]*" data-original="([^"]+)"', html)
        if pic_m:
            pic = pic_m.group(1)
        
        category = ""
        year = ""
        actor = ""
        director = ""
        remark = ""
        
        cat_m = re.search(r'<span class="fed-text-muted">分类：</span><a[^>]*>([^<]+)</a>', html)
        if cat_m:
            category = cat_m.group(1).strip()
        
        year_m = re.search(r'<span class="fed-text-muted">年份：</span><a[^>]*>(\d+)</a>', html)
        if year_m:
            year = year_m.group(1).strip()
        
        score_m = re.search(r'<span class="fed-list-score[^"]*">([^<]+)</span>', html)
        if score_m:
            remark = score_m.group(1).strip() + "分"
        
        vod_data = {
            "vod_id": vod_id,
            "vod_name": title or "未知视频",
            "vod_pic": pic,
            "vod_remarks": remark,
            "vod_actor": actor,
            "vod_director": director,
            "vod_content": "",
            "vod_play_from": "播放",
            "vod_play_url": f"播放${vod_id}",
        }
        
        return {"list": [vod_data]}

    def searchContent(self, key, quick, pg="1"):
        page = pg or "1"
        url = f"{self.host}/cn/home/web/index.php/vod/search.html"
        params = {"wd": key, "page": page}
        try:
            html = self.fetch(url, headers=self.headers, params=params, timeout=10).text
        except:
            return {"list": [], "page": int(page)}
        
        items = []
        pattern = r'<a[^>]*href="(/cn/home/web/index.php/vod/play/id/(\d+)/[^"]*)"[^>]*>([^<]+)</a>'
        matches = re.findall(pattern, html)
        seen = set()
        for href, vod_id, title in matches:
            if vod_id in seen:
                continue
            seen.add(vod_id)
            title = title.strip()
            if not title or title in ("立即播放", "报错", "刷新", "分享", "上一集", "下一集"):
                continue
            items.append({
                "vod_id": str(vod_id),
                "vod_name": title,
                "vod_pic": "",
                "vod_remarks": "",
            })
        
        return {"list": items[:30], "page": int(page)}
    def playerContent(self, flag, id, vipFlags):
        vod_id = str(id).strip()
        if vod_id.startswith("http"):
            if ".m3u8" in vod_id:
                return {
                    "parse": 0,
                    "url": vod_id,
                    "header": {"User-Agent": self.headers.get("User-Agent", "")},
                }
            return {"parse": 0, "url": vod_id, "header": self.headers}
        
        url = f"{self.host}/cn/home/web/index.php/vod/play/id/{vod_id}/sid/1/nid/1.html"
        try:
            html = self.fetch(url, headers=self.headers, timeout=10).text
        except:
            return {"parse": 1, "url": url, "header": self.headers}
        
        pattern = r'var player_data=(\{.*?\})'
        m = re.search(pattern, html, re.DOTALL)
        if not m:
            return {"parse": 1, "url": url, "header": self.headers}
        
        try:
            data = json.loads(m.group(1))
        except:
            return {"parse": 1, "url": url, "header": self.headers}
        
        play_url = data.get("url", "")
        if not play_url:
            return {"parse": 1, "url": url, "header": self.headers}
        
        if not play_url.startswith("http"):
            play_url = urllib.parse.urljoin(self.host, play_url)
        
        if ".m3u8" in play_url:
            return {
                "parse": 0,
                "url": play_url,
                "header": {"User-Agent": self.headers.get("User-Agent", "")},
            }
        
        return {"parse": 0, "url": play_url, "header": self.headers}

    def recommendContent(self, ids, pg):
        vod_id = str(ids[0]) if ids else "0"
        url = f"{self.host}/cn/home/web/index.php/vod/play/id/{vod_id}/sid/1/nid/1.html"
        try:
            html = self.fetch(url, headers=self.headers, timeout=10).text
        except:
            return {"list": []}
        
        items = []
        pattern = r'<li class="fed-list-item[^"]*">.*?<a class="fed-list-pics[^"]*" href="([^"]+)"[^>]*data-original="([^"]+)"[^>]*>.*?<span class="fed-list-score[^"]*">([^<]*)</span>.*?</a>.*?<a class="fed-list-title[^"]*" href="[^"]*" target="[^"]*">([^<]*)</a>'
        matches = re.findall(pattern, html, re.DOTALL)
        for match in matches[:12]:
            href, pic, score, title = match
            if not href or not title:
                continue
            rid = self._extract_vod_id(href)
            items.append({
                "vod_id": str(rid),
                "vod_name": title.strip(),
                "vod_pic": pic,
                "vod_remarks": score.strip() + "分" if score else "",
            })
        
        return {"list": items}

    def destroy(self):
        pass




    def _is_fake_image_stream(self, text, source_url):
        low_url = (source_url or "").lower()
        for sig in ("doyinapi", "svip", "imgcdn", "photo"):
            if sig in low_url:
                return True
        for line in str(text or "").split("\n"):
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            low = line.lower().split("?")[0]
            if low.endswith((".png", ".jpg", ".jpeg", ".webp")):
                return True
        return False

    def _resolve_main_dir(self, lines, source_url):
        import posixpath
        parsed = urllib.parse.urlparse(source_url)
        main_dir = posixpath.dirname(parsed.path)
        if not main_dir.endswith("/"):
            main_dir += "/"
        
        for line in lines:
            if not line.startswith("#EXT-X-KEY") or "URI=" not in line:
                continue
            m = re.search(r'URI="([^"]+)"', line)
            if not m:
                continue
            key_uri = m.group(1)
            key_url = key_uri if key_uri.startswith("http") else urllib.parse.urljoin(source_url, key_uri)
            key_path = urllib.parse.urlparse(key_url).path
            key_dir = posixpath.dirname(key_path)
            if key_dir and key_dir != "/":
                return key_dir + "/"
        return main_dir

    def _rewrite_m3u8_tag(self, line, source_url):
        if line.startswith("#EXT-X-KEY") or line.startswith("#EXT-X-MAP"):
            def repl(match):
                uri = match.group(1)
                if uri.startswith(("http://", "https://")):
                    return 'URI="' + uri + '"'
                return 'URI="' + urllib.parse.urljoin(source_url, uri) + '"'
            return re.sub(r'URI="([^"]+)"', repl, line)
        if line and not line.startswith("#"):
            if line.startswith(("http://", "https://")):
                return line
            return urllib.parse.urljoin(source_url, line)
        return line

    def _filter_segments(self, lines, source_url, main_dir):
        segments = []
        pending = []
        removed = 0
        kept = 0
        
        for line in lines:
            if line.startswith("#EXTINF"):
                pending = [line]
                continue
            if pending and line.startswith("#"):
                pending.append(line)
                continue
            if pending:
                media_url = urllib.parse.urljoin(source_url, line)
                media_path = urllib.parse.urlparse(media_url).path
                if media_path.startswith(main_dir):
                    segments.extend(pending)
                    segments.append(media_url)
                    kept += 1
                else:
                    removed += 1
                pending = []
                continue
            if line.startswith("#"):
                segments.append(line)
            else:
                segments.append(urllib.parse.urljoin(source_url, line))
        
        return segments, removed, kept

    def _dedup_tags(self, segments, source_url):
        NOISE = ("#EXT-X-DISCONTINUITY", "#EXT-X-KEY:METHOD=NONE")
        out = []
        for line in segments:
            line = self._rewrite_m3u8_tag(line, source_url)
            if line in NOISE:
                if not out or out[-1] in NOISE:
                    continue
            out.append(line)
        while len(out) > 1 and out[-1] in NOISE:
            out.pop()
        return out

    def _clean_m3u8_multi(self, lines, source_url):
        out = []
        for line in lines:
            if line.startswith("#"):
                out.append(line)
                continue
            child = urllib.parse.urljoin(source_url, line)
            if ".m3u8" in child.lower():
                out.append(child)
            else:
                out.append(child)
        return "\n".join(out) + "\n"

    def _clean_m3u8(self, text, source_url):
        lines = [l.strip() for l in str(text or "").replace("\r", "").split("\n") if l.strip()]
        if not lines:
            return "#EXTM3U\n"

        if self._is_fake_image_stream(text, source_url):
            restored = text
            for ext in (".png", ".jpeg", ".jpg", ".webp"):
                restored = restored.replace(ext, ".ts")
            self.log("检测到图片流伪装，已还原扩展名 -> .ts，跳过广告过滤")
            return restored

        if any(l.startswith("#EXT-X-STREAM-INF") for l in lines):
            return self._clean_m3u8_multi(lines, source_url)

        main_dir = self._resolve_main_dir(lines, source_url)

        segments, removed, kept = self._filter_segments(lines, source_url, main_dir)

        if kept == 0 and removed > 0:
            self.log("广告过滤命中全部分片，判定锚点失效，回退为不过滤模式")
            out = [self._rewrite_m3u8_tag(l, source_url) for l in lines]
            return "\n".join(out) + "\n"

        if removed:
            self.log(f"m3u8已过滤广告分片: {removed}个，保留正片: {kept}个")

        out = self._dedup_tags(segments, source_url)
        return "\n".join(out) + "\n"

    def localProxy(self, param):
        try:
            if isinstance(param, dict):
                target = param.get("url", "") or param.get("source", "")
            else:
                target = str(param or "")
            
            if target.startswith("url="):
                target = target[4:]
            elif "url=" in target:
                qs = urllib.parse.parse_qs(urllib.parse.urlparse(target).query)
                if "url" in qs:
                    target = qs["url"][0]
            
            target = urllib.parse.unquote(str(target or ""))
            if not target or not re.match(r"^https?://", target, re.I):
                return [400, "text/plain", b"invalid url"]

            resp = self.fetch(target, headers=self.headers, timeout=12)
            if not resp:
                return [502, "text/plain", b"fetch failed"]
            
            content = getattr(resp, "content", b"") or b""
            if not content and getattr(resp, "text", ""):
                content = resp.text.encode("utf-8", errors="ignore")
            if not content:
                return [502, "text/plain", b"empty content"]

            if b"#EXTM3U" in content[:256]:
                cleaned = self._clean_m3u8(content.decode("utf-8", errors="ignore"), target)
                return [200, "application/vnd.apple.mpegurl", cleaned.encode("utf-8")]

            return [200, "application/octet-stream", content]
        except Exception as e:
            return [500, "text/plain", f"localProxy error: {e}".encode("utf-8", errors="ignore")]