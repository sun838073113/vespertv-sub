import sys
import re
import json
import time
import base64
import urllib.parse

sys.path.append('..')

try:
    from base.spider import Spider
except ImportError:
    import requests as rq

    class Spider:
        def fetch(self, url, headers=None, **kw):
            kw.pop('timeout', None)
            r = rq.get(url, headers=headers, timeout=10, **kw)
            r.encoding = 'utf-8'
            return r


class Spider(Spider):

    def getName(self):
        return "柯南影视"

    def init(self, extend=""):
        if isinstance(extend, list):
            self.extend = ''
        else:
            self.extend = extend or ''
        self.host = "https://www.knvod.com"
        self.header = {
            'User-Agent': 'Mozilla/5.0 (Linux; Android 13) AppleWebKit/537.36',
            'Referer': self.host + '/',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'zh-CN,zh;q=0.9',
            'Accept-Encoding': 'gzip, deflate',
        }

    def _txt(self, url, referer=None, timeout=10):
        headers = dict(self.header)
        if referer:
            headers['Referer'] = referer
        try:
            rsp = self.fetch(url, headers=headers, timeout=timeout)
            try:
                rsp.encoding = 'utf-8'
            except Exception:
                pass
            return rsp.text
        except Exception:
            return ''

    def _fixPic(self, pic):
        if not pic:
            return pic
        if pic.startswith('//'):
            pic = 'https:' + pic
        elif pic.startswith('/'):
            pic = self.host + pic
        elif pic.startswith('http://'):
            pic = pic.replace('http://', 'https://', 1)
        return pic

    def _match(self, pattern, text, default=''):
        m = re.search(pattern, text, re.S)
        return m.group(1).strip() if m else default

    def _parseList(self, text):
        videos = []
        seen = set()

        exp_matches = list(re.finditer(
            r'<a[^>]*class="[^"]*public-list-exp[^"]*"[^>]*href="/vdetail/(\d+)\.html"[^>]*>(.*?)</a>',
            text, re.S
        ))

        for m in exp_matches:
            vid = m.group(1)
            if vid in seen:
                continue
            seen.add(vid)

            before = text[max(0, m.start() - 600):m.start()]

            pic = ''
            ds_m = re.search(r'data-src="([^"]+)"', before)
            if ds_m:
                pic = self._fixPic(ds_m.group(1))

            if not pic:
                url_m = re.search(r'url\(([^)]+)\)', before)
                if url_m:
                    pic = self._fixPic(url_m.group(1))

            if not pic:
                inner = m.group(2)
                ds2 = re.search(r'data-src="([^"]+)"', inner)
                if ds2:
                    pic = self._fixPic(ds2.group(1))

            name = ''
            title_m = re.search(r'title="([^"]+)"', m.group(0))
            if title_m:
                name = title_m.group(1).strip()
            if not name:
                alt_m = re.search(r'alt="([^"]+)"', m.group(2))
                if alt_m:
                    name = alt_m.group(1).strip().replace('封面图', '')

            after = text[m.end():m.end() + 600]
            r_m = re.search(r'public-list-prb[^>]*>([^<]+)', after)
            remark = r_m.group(1).strip() if r_m else ''

            videos.append({
                'vod_id': vid,
                'vod_name': name,
                'vod_pic': pic,
                'vod_remarks': remark,
            })

        if not videos:
            cards = re.findall(r'href="/vdetail/(\d+)\.html"', text)
            seen2 = set()
            for vid in cards:
                if vid in seen2:
                    continue
                seen2.add(vid)
                pos = text.find('/vdetail/{}.html'.format(vid))
                context = text[max(0, pos - 400):pos + 400]
                pic = ''
                url_m = re.search(r'url\(([^)]+)\)', context)
                if url_m:
                    pic = self._fixPic(url_m.group(1))
                if not pic:
                    ds_m = re.search(r'data-src="([^"]+)"', context)
                    if ds_m:
                        pic = self._fixPic(ds_m.group(1))
                name = ''
                alt_m = re.search(r'alt="([^"]+)"', context)
                if alt_m:
                    name = alt_m.group(1).strip().replace('封面图', '')
                title_m = re.search(r'title="([^"]+)"', context)
                if title_m:
                    name = title_m.group(1).strip()
                videos.append({
                    'vod_id': vid,
                    'vod_name': name,
                    'vod_pic': pic,
                    'vod_remarks': '',
                })

        return videos

    def homeContent(self, filter):
        result = {}
        classes = [
            {'type_id': '1', 'type_name': '电影'},
            {'type_id': '2', 'type_name': '电视剧'},
            {'type_id': '3', 'type_name': '动漫'},
            {'type_id': '4', 'type_name': '综艺'},
        ]
        result['class'] = classes

        videos = []
        seen = set()
        for tid in ['1', '2', '3', '4']:
            html = self._txt(self.host + '/vshow/{}-----------.html'.format(tid))
            if html:
                for v in self._parseList(html):
                    if v['vod_id'] not in seen:
                        seen.add(v['vod_id'])
                        videos.append(v)
            if len(videos) >= 72:
                break
        result['list'] = videos
        self._home_list = videos
        return result

    def homeVideoContent(self):
        cached = getattr(self, '_home_list', None)
        if cached:
            return {"list": cached}
        return {"list": self.homeContent(False).get('list', [])}

    def categoryContent(self, tid, pg, filter, extend):
        url = self.host + '/vshow/{}--------{}---.html'.format(tid, pg)
        html = self._txt(url)
        videos = []
        if html:
            videos = self._parseList(html)
        return {
            "list": videos,
            "page": pg,
            "pagecount": 9999,
            "limit": len(videos),
            "total": 999999,
        }

    def detailContent(self, ids):
        if isinstance(ids, str):
            ids = [ids]
        vod_id = ids[0]

        url = self.host + '/vdetail/{}.html'.format(vod_id)
        html = self._txt(url)
        if not html:
            return {"list": []}

        title = self._match(r'<h3[^>]*>(.*?)</h3>', html)
        if title:
            title = re.sub(r'<[^>]+>', '', title).strip()

        pic = ''
        dp_m = re.search(r'detail-pic[^>]*>.*?data-src="([^"]+)"', html, re.S)
        if dp_m:
            pic = self._fixPic(dp_m.group(1))
        if not pic:
            st_m = re.search(r'slide-time-img2[^>]*>.*?data-src="([^"]+)"', html, re.S)
            if st_m:
                pic = self._fixPic(st_m.group(1))
        if not pic:
            for ds_m in re.finditer(r'data-src="([^"]+)"', html):
                img_url = ds_m.group(1)
                if 'base64' in img_url or 'imgapi' in img_url or 'baidu' in img_url:
                    continue
                if re.search(r'\.(jpg|jpeg|png|webp|gif)', img_url, re.I):
                    pic = self._fixPic(img_url)
                    break

        desc = ''
        m = re.search(r'id="height_limit"[^>]*>(.*?)</div>', html, re.S)
        if m:
            desc = re.sub(r'<[^>]+>', '', m.group(1)).strip().replace('&nbsp;', ' ')

        actor = ''
        m = re.search(r'主演：</em>(.*?)</li>', html, re.S)
        if m:
            actor = ' '.join(re.findall(r'>([^<]+)</a>', m.group(1)))

        director = ''
        m = re.search(r'导演\s*:</strong>(.*?)</div>', html, re.S)
        if m:
            director = ' '.join(re.findall(r'>([^<]+)</a>', m.group(1)))

        type_name = ''
        m = re.search(r'类型：</em>(.*?)</li>', html, re.S)
        if m:
            type_name = ' '.join(re.findall(r'>([^<]+)</a>', m.group(1)))

        area = self._match(r'地区：</em>([^<]+)</li>', html)

        year = self._match(r'年份：</em>([^<]+)</li>', html)

        from_names = re.findall(r'<a class="swiper-slide">.*?&nbsp;([^<]+)<span class="badge">', html)

        uls = re.findall(
            r'(<ul[^>]*class="[^"]*anthology-list-play[^"]*"[^>]*>.*?</ul>)',
            html, re.S
        )

        play_from = []
        play_url = []
        name_counts = {}
        unstable_lines = set(['推荐', '推荐2', '超快③', '超快l', '超快I', '超快Ⅰ'])

        for i, ul in enumerate(uls):
            name = from_names[i].strip() if i < len(from_names) else '线路{}'.format(i + 1)
            if name in unstable_lines:
                continue
            if name in name_counts:
                name_counts[name] += 1
                name = name + str(name_counts[name])
            else:
                name_counts[name] = 1
            play_from.append(name)

            items = re.findall(
                r'<a[^>]+href="(/vplay/\d+-\d+-\d+\.html)"[^>]*>([^<]+)</a>',
                ul
            )
            items.reverse()

            urls = []
            for href, ep_name in items:
                ep_name = ep_name.strip()
                play_link = self.host + href
                urls.append('{}${}'.format(ep_name, play_link))

            play_url.append('#'.join(urls))

        if play_from and play_url:
            pairs = list(zip(play_from, play_url))
            def _line_rank(pair):
                name = pair[0]
                if name.startswith('超稳'):
                    return 0
                if name.startswith('蓝光') or name.startswith('移动'):
                    return 1
                return 2
            pairs.sort(key=_line_rank)
            play_from = [x[0] for x in pairs]
            play_url = [x[1] for x in pairs]

        vod = {
            "vod_id": vod_id,
            "vod_name": title,
            "vod_pic": pic,
            "type_name": type_name,
            "vod_year": year,
            "vod_area": area,
            "vod_remarks": "",
            "vod_actor": actor,
            "vod_director": director,
            "vod_content": desc,
            "vod_play_from": "$$$".join(play_from),
            "vod_play_url": "$$$".join(play_url),
        }
        return {"list": [vod]}

    def searchContent(self, key, quick, pg="1"):
        url = self.host + '/search/{}-------------.html'.format(urllib.parse.quote(key))
        html = self._txt(url)
        videos = []
        if html:
            videos = self._parseList(html)
        return {"list": videos}

    def searchContentPage(self, key, quick, pg):
        return self.searchContent(key, quick, pg)

    def _is_direct_media(self, url):
        url = (url or "").lower()
        return ".m3u8" in url or ".mp4" in url or ".flv" in url or ".mkv" in url

    def _is_official_source(self, url):
        url = (url or "").lower()
        keys = (
            "mgtv.com", "youku.com", "iqiyi.com", "qiyi.com",
            "v.qq.com", "qq.com", "bilibili.com", "le.com",
            "sohu.com", "pptv.com", "1905.com",
        )
        return any(k in url for k in keys) and not self._is_direct_media(url)

    def _aes_cbc_decrypt_text(self, cipher_text):
        try:
            from Crypto.Cipher import AES
            key = cipher_text[-32:-16].encode("utf-8")
            iv = cipher_text[-16:].encode("utf-8")
            data = base64.b64decode(cipher_text[:-32])
            raw = AES.new(key, AES.MODE_CBC, iv).decrypt(data)
            pad = raw[-1] if raw else 0
            if 0 < pad <= 16:
                raw = raw[:-pad]
            return raw.decode("utf-8", "ignore")
        except Exception:
            return ""

    def _decode_bfq_result(self, result):
        text = self._aes_cbc_decrypt_text(result or "")
        if not text:
            return {}
        try:
            return json.loads(text)
        except Exception:
            return {}

    def _resolve_official_to_media(self, src_url):
        if not src_url or not self._is_official_source(src_url):
            return ""
        try:
            page_url = "https://bfq.txnp.cn/player?url=" + urllib.parse.quote(src_url, safe="")
            referer = "https://bfq.txnp.cn/excessive?url=" + urllib.parse.quote(src_url, safe="")
            html = self._txt(page_url, referer=referer, timeout=10)
            result = self._match(r'let\s+result\s*=\s*"([^"]+)"', html)
            data = self._decode_bfq_result(result)
            video = ((data.get("video_info") or {}).get("video") or {})
            media = (video.get("url") or "").replace("\\/", "/")
            if media and self._is_direct_media(media):
                if ".m3u8" in media:
                    media = self._resolve_m3u8_child(media, referer=page_url)
                return media
        except Exception:
            pass
        return ""

    def _resolve_m3u8_child(self, m3u8_url, referer=""):
        text = self._txt(m3u8_url, referer=referer or self.host + "/", timeout=10)
        if not text or "#EXTM3U" not in text:
            return m3u8_url
        lines = [x.strip() for x in text.splitlines() if x.strip()]
        for i, line in enumerate(lines):
            if line.startswith("#EXT-X-STREAM-INF"):
                for nxt in lines[i + 1:]:
                    if nxt and not nxt.startswith("#"):
                        return urllib.parse.urljoin(m3u8_url, nxt)
        return m3u8_url

    def _build_parse_url(self, play_url, next_link="", title=""):
        if not play_url:
            return ""
        parse_url = "https://xn--ewr.211997.xyz/ppy.php?url=" + play_url
        if next_link:
            if str(next_link).startswith("//"):
                parse_url += "&next=" + next_link
            elif str(next_link).startswith("http"):
                parse_url += "&next=//" + str(next_link).replace("https://", "").replace("http://", "")
            else:
                parse_url += "&next=//www.knvod.com" + str(next_link)
        if title:
            parse_url += "&title=" + urllib.parse.quote(title)
        return parse_url

    def playerContent(self, flag, id, vipFlags):
        if not id:
            return {"parse": 1, "playUrl": "", "url": ""}

        url = id if str(id).startswith("http") else self.host + id

        if self._is_official_source(url):
            resolved = self._resolve_official_to_media(url)
            if resolved:
                return {
                    "parse": 0,
                    "playUrl": "",
                    "url": resolved,
                    "header": {
                        "User-Agent": self.header["User-Agent"],
                        "Referer": "https://bfq.txnp.cn/",
                    },
                    "format": "application/x-mpegURL" if ".m3u8" in resolved else "",
                    "contentType": "application/x-mpegURL" if ".m3u8" in resolved else "",
                }

        if self._is_direct_media(url):
            return {
                "parse": 0,
                "playUrl": "",
                "url": url,
                "header": {
                    "Referer": self.host + '/',
                    "User-Agent": self.header['User-Agent'],
                },
                "format": "application/x-mpegURL" if ".m3u8" in url else "",
                "contentType": "application/x-mpegURL" if ".m3u8" in url else "",
            }

        try:
            html = self._txt(url, referer=self.host + '/', timeout=10)
            if html:
                iframes = re.findall(r'<iframe[^>]+src=["\']([^"\']+)["\']', html, re.S | re.I)
                for ifr in iframes:
                    if self._is_direct_media(ifr):
                        return {
                            "parse": 0,
                            "playUrl": "",
                            "url": ifr,
                            "header": {
                                "Referer": self.host + '/',
                                "User-Agent": self.header['User-Agent'],
                            },
                        }

                m = re.search(r'var\s+player_[a-zA-Z0-9_]+\s*=\s*(\{.*?\})\s*</script>', html, re.S)
                if m:
                    pdata = json.loads(m.group(1))
                    purl = pdata.get('url', '')
                    next_link = pdata.get('link_next', '')
                    title = ((pdata.get('vod_data') or {}).get('vod_name') or '')
                    enc = str(pdata.get('encrypt', '0'))
                    if enc == '1':
                        purl = urllib.parse.unquote(purl)
                    elif enc == '2':
                        try:
                            purl = urllib.parse.unquote(base64.b64decode(purl).decode('utf-8', 'ignore'))
                        except Exception:
                            pass
                    if purl and self._is_direct_media(purl):
                        if ".m3u8" in purl:
                            purl = self._resolve_m3u8_child(purl, referer=url)
                        return {
                            "parse": 0,
                            "playUrl": "",
                            "url": purl,
                            "header": {
                                "Referer": self.host + '/',
                                "User-Agent": self.header['User-Agent'],
                            },
                            "format": "application/x-mpegURL" if ".m3u8" in purl else "",
                            "contentType": "application/x-mpegURL" if ".m3u8" in purl else "",
                        }

                    if purl and self._is_official_source(purl):
                        resolved = self._resolve_official_to_media(purl)
                        if resolved:
                            return {
                                "parse": 0,
                                "playUrl": "",
                                "url": resolved,
                                "header": {
                                    "Referer": "https://bfq.txnp.cn/",
                                    "User-Agent": self.header['User-Agent'],
                                },
                                "format": "application/x-mpegURL" if ".m3u8" in resolved else "",
                                "contentType": "application/x-mpegURL" if ".m3u8" in resolved else "",
                            }

                    if purl:
                        parse_url = self._build_parse_url(purl, next_link, title)
                        return {
                            "parse": 1,
                            "playUrl": "",
                            "url": parse_url,
                            "header": {
                                "Referer": "https://xn--ewr.211997.xyz/",
                                "User-Agent": self.header['User-Agent'],
                            },
                        }

                media_m = re.search(r'["\'](https?://[^"\']+\.(?:m3u8|mp4)[^"\']*)["\']', html, re.I)
                if media_m:
                    media = media_m.group(1)
                    return {
                        "parse": 0,
                        "playUrl": "",
                        "url": media,
                        "header": {
                            "Referer": self.host + '/',
                            "User-Agent": self.header['User-Agent'],
                        },
                    }
        except Exception:
            pass

        return {
            "parse": 1,
            "playUrl": "",
            "url": url,
            "header": {
                "Referer": self.host + '/',
                "User-Agent": self.header['User-Agent'],
            },
        }

    def localProxy(self, param):
        try:
            import urllib.parse
            url = param.get("url", "") if isinstance(param, dict) else ""
            if not url:
                url = urllib.parse.parse_qs(param).get("url", [""])[0] if isinstance(param, str) else ""
            if url:
                rsp = self.fetch(url, headers=self.header, timeout=10)
                content = rsp.content if hasattr(rsp, "content") else b""
                ctype = rsp.headers.get("Content-Type", "video/MP2T") if hasattr(rsp, "headers") else "video/MP2T"
                return [200, ctype, content, ""]
        except Exception:
            pass
        return [200, "video/MP2T", b"", ""]

    def destroy(self):
        pass

    def close(self):
        self.destroy()


if __name__ == '__main__':
    spider = Spider()
    spider.init()
