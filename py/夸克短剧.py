# -*- coding: utf-8 -*-
# 夸克短剧 v1.0.0 - 凡人修仙 Python Spider（纯直连）
# 站点: https://kuakeduanju.com/drama  SSR 站: /drama 列表(?page=&access=free|vip)
# /ranking 排行榜(50) /tags 题材+片商 /tag/<slug> /producer/<id> /search?q=
# 详情 /drama/<idSlug> 选集 /drama/<idSlug>/ep/<n>，SSR 序列化数据带签名 MP4 直链(HEVC)
# 铁律: init 不联网; 取播限时; 禁后台线程; 禁类级锁; Python 3.8 语法
import re
import json
import time
import base64
import html as _html
import requests
from urllib.parse import urljoin, quote, parse_qs
from base.spider import Spider

# /tags 拉取失败时的兜底快照(2026-12-23 实测: 8 片商共 983 部, 324 题材)
_FALLBACK_PRODUCERS = [('4', '黄果ai短剧', 360), ('2', '野果短剧', 176), ('8', '黄豆魔改短剧', 140), ('5', '2048AI短剧', 112), ('7', '荔枝短剧', 75), ('3', '51短剧', 51), ('6', '91成人短剧', 36), ('1', '橙果短剧', 33)]
_FALLBACK_TAGS = [('cheng-ren', '成人', 499), ('du-shi', '都市', 448), ('jin-ji', '禁忌', 215), ('hou-gong', '后宫', 214), ('shu-nv', '熟女', 201), ('ren-qi', '人妻', 132), ('xiao-yuan', '校园', 123), ('da-nan-zhu', '大男主', 120), ('lv-mao', '绿帽', 105), ('ni-xi', '逆袭', 102), ('tiao-jiao', '调教', 101), ('luan-lun', '乱伦', 99), ('qi-huan', '奇幻', 99), ('nao-dong', '脑洞', 98), ('lun-li', '伦理', 96), ('qiang-zhi', '强制', 88), ('ai-mei', '暧昧', 84), ('chu-gui', '出轨', 79), ('lian-ai', '恋爱', 77), ('xi-tong', '系统', 77), ('gu-zhuang', '古装', 71), ('zhi-chang', '职场', 68), ('chao-neng-li', '超能力', 63), ('chuan-yue', '穿越', 59), ('ca-bian', '擦边', 51), ('fan-zui', '犯罪', 50), ('tian-chong', '甜宠', 48), ('xue-sheng', '学生', 48), ('mu-zi', '母子', 47), ('sm-2', 'SM', 46), ('xuan-yi', '悬疑', 45), ('zhu-pu', '主仆', 43), ('qiu-sheng', '求生', 41), ('fu-chou', '复仇', 40), ('nan-tong', '男同', 40), ('hao-men', '豪门', 39), ('nian-xia', '年下', 38), ('you-xi', '游戏', 38), ('tong-ren', '同人', 37), ('si-wa', '丝袜', 36), ('yu-le-quan', '娱乐圈', 35), ('chong-sheng', '重生', 34), ('xuan-huan', '玄幻', 33), ('ling-yi', '灵异', 31), ('mo-gai', '魔改', 31), ('ke-huan', '科幻', 28), ('quan-mou', '权谋', 28), ('xian-xia', '仙侠', 28), ('mao-xian', '冒险', 27), ('nve-lian', '虐恋', 27), ('xiang-cun', '乡村', 26), ('wang-hong', '网红', 25), ('yu-jie', '御姐', 25), ('da-nv-zhu', '大女主', 23), ('dong-zuo', '动作', 23), ('fan-cha', '反差', 23), ('kong-bu', '恐怖', 23), ('shao-nv', '少女', 23), ('mo-shi', '末世', 22), ('xi-ju', '喜剧', 22), ('ba-zong', '霸总', 21), ('nv-shen', '女神', 20), ('qi-yue', '契约', 20), ('fan-zhuan', '反转', 19), ('bai-he', '百合', 18), ('jie-di', '姐弟', 18), ('wu-xia', '武侠', 18), ('xiao-hua', '校花', 18), ('xing-zhuan', '性转', 17), ('ji-qing', '激情', 16), ('lan-jiao', '滥交', 15), ('xiu-xian', '修仙', 15), ('nv-zong-cai', '女总裁', 14), ('yin-luan', '淫乱', 14), ('zhi-fu', '制服', 14), ('jia-ting', '家庭', 12), ('ti-yu', '体育', 12), ('tong-shi', '同事', 12), ('da-lian', '打脸', 10), ('duo-ren', '多人', 10), ('gong-ting', '宫廷', 9), ('mei-tui', '美腿', 9), ('luan-lun-jing-xuan', '乱伦精选', 8), ('du-xin-shu', '读心术', 6), ('mei-ru', '美乳', 6), ('qian-ren', '前任', 6), ('wu-tao', '无套', 6), ('you-huo', '诱惑', 6), ('1vn', '1VN', 5), ('cosplay-2', 'Cosplay', 5), ('min-guo', '民国', 5), ('qun-p', '群P', 5), ('yi-jie', '异界', 5), ('yu-wang', '欲望', 5), ('yue-jie', '越界', 5), ('ai-man-ju', 'AI漫剧', 4), ('dong-man', '动漫', 4), ('ma-ma', '妈妈', 4), ('nian-dai', '年代', 4), ('qian-gui-ze', '潜规则', 4), ('shen-yi', '神医', 4), ('shuang-fei', '双飞', 4), ('tou-qing', '偷情', 4), ('yan-yu', '艳遇', 4), ('yi-yuan', '医院', 4), ('zhi-bo', '直播', 4), ('zhuan-shu-mu-gou', '专属母狗', 4), ('fu-nv', '父女', 3), ('hou-ru', '后入', 3), ('huan-qi', '换妻', 3), ('jue-xing', '觉醒', 3), ('kou-jiao', '口交', 3), ('nei-she', '内射', 3), ('nv-xing-xiang', '女性向', 3), ('qin-fan', '侵犯', 3), ('qing-gan', '情感', 3), ('xiong-mei', '兄妹', 3), ('3p', '3P', 2), ('an-lian', '暗恋', 2), ('chuan-shu', '穿书', 2), ('dong-bei-yu-jie', '东北雨姐', 2), ('fu-qi', '夫妻', 2), ('gao-chao', '高潮', 2), ('gong-dou', '宫斗', 2), ('guai-wu', '怪物', 2), ('hei-bang', '黑帮', 2), ('hei-dao-qian-jin', '黑道千金', 2), ('hu-shi', '护士', 2), ('hu-yao', '狐妖', 2), ('jian-shen', '健身', 2), ('jie-mei', '姐妹', 2), ('lao-shi', '老师', 2), ('lei-si', '蕾丝', 2), ('lie-qi', '猎奇', 2), ('lin-ju', '邻居', 2), ('luo-li', '萝莉', 2), ('meng-yan', '蒙眼', 2), ('meng-yi-qin', '孟以钦', 2), ('meng-zhai', '萌宅', 2), ('mo-fa', '魔法', 2), ('mu-nv', '母女', 2), ('nian-shang', '年上', 2), ('ol', 'OL', 2), ('shu-mu', '熟母', 2), ('shuang-xiu', '双修', 2), ('xi-tong-jue-xing', '系统觉醒', 2), ('xi-you', '西游', 2), ('ye-wai', '野外', 2), ('yi-shi', '异世', 2), ('you-lun', '游轮', 2), ('zhui-xu', '赘婿', 2), ('zong-cai', '总裁', 2), ('an-hei', '暗黑', 1), ('bao-an', '保安', 1), ('bao-fu-2', '暴富', 1), ('bao-li', '暴力', 1), ('bei-pan-fu-chou', '背叛复仇', 1), ('bei-tai', '备胎', 1), ('bi-hun', '逼婚', 1), ('bian-shen', '变身', 1), ('bing-du', '病毒', 1), ('bu-ding-da-fa', '布丁大法', 1), ('che-zhen', '车震', 1), ('chen-lun', '沉沦', 1), ('chi-gua', '吃瓜', 1), ('chi-luo-te-gong', '赤裸特工', 1), ('chong-feng', '重逢', 1), ('chu-nv', '处女', 1), ('chu-shou', '触手', 1), ('chuan-da', '穿搭', 1), ('chuan-shuo', '传说', 1), ('da-ma', '大码', 1), ('da-wei-dai', '大胃袋', 1), ('dao-de', '道德', 1), ('di-1-ji', '第1集', 1), ('dian-jing-zhu-bo', '电竞主播', 1), ('dong-hang', '东航', 1), ('e-mo-qi-yue', '恶魔契约', 1), ('fang-dong', '房东', 1), ('fei-ji-bei', '飞机杯', 1), ('feng-shen-bei', '封神杯', 1), ('gai-bian', '改编', 1), ('gang-qin', '钢琴', 1), ('gao-leng', '高冷', 1), ('gu-feng', '古风', 1), ('gu-huo-zai', '古惑仔', 1), ('gui-mi', '闺蜜', 1), ('gui-yi-qiu-sheng', '诡异求生', 1), ('gui-ze-guai-tan', '规则怪谈', 1), ('hai-zei-wang', '海贼王', 1), ('he-zu', '合租', 1), ('hei-hong', '黑红', 1), ('hei-ren', '黑人', 1), ('hei-run-run', '黑润润', 1), ('hong-guo-fan-che-ji', '红果翻车记', 1), ('hua-pi', '画皮', 1), ('hun-yin', '婚姻', 1), ('jia-jiao', '家教', 1), ('jia-ting-lun-li', '家庭伦理', 1), ('jiao-lian', '教练', 1), ('jie-jie', '姐姐', 1), ('jie-mei-hua', '姐妹花', 1), ('jin-shou-zhi', '金手指', 1), ('jiu-dian', '酒店', 1), ('jiu-ge', '纠葛', 1), ('jiu-qing', '旧情', 1), ('ju-ru', '巨乳', 1), ('ju-ru-fei-tun', '巨乳肥臀', 1), ('kong-jie', '空姐', 1), ('kong-shao', '空少', 1), ('kong-zhi', '控制', 1), ('kun-bang', '捆绑', 1), ('la-zhu', '蜡烛', 1), ('lao-ban', '老板', 1), ('lao-wai', '老外', 1), ('liang-zi', '良子', 1), ('lie-shou', '猎手', 1), ('ling-ju', '领居', 1), ('ling-ru', '凌辱', 1), ('liu-da-pao', '刘大炮', 1), ('luan-jiao', '乱叫', 1), ('mai-shen', '卖身', 1), ('mao-mi', '猫咪', 1), ('mei-nv', '美女', 1), ('mei-zhe-wu-jiang', '媚者无疆', 1), ('mi-na', '米娜', 1), ('mo-shi-chong-sheng', '末世重生', 1), ('mu-zi-luan-lun', '母子乱伦', 1), ('nai-lu-tuo', '奶露拖', 1), ('nan-pin', '男频', 1), ('nian-ling-fan-cha-tai-nai', '年龄反差太奶', 1), ('nv-di', '女帝', 1), ('nv-xing-cheng-zhang', '女性成长', 1), ('nv-zhuang', '女装', 1), ('ou-xiang', '偶像', 1), ('pang-xiong', '胖熊', 1), ('pao-you', '炮友', 1), ('qi-cheng', '骑乘', 1), ('qi-yu', '奇遇', 1), ('qian-fu', '潜伏', 1), ('qian-jin', '千金', 1), ('qian-qi', '前妻', 1), ('qian-ru', '潜入', 1), ('qing-lou', '青楼', 1), ('qing-mei-zhu-ma', '青梅竹马', 1), ('qing-yu', '情欲', 1), ('qiu-jin', '囚禁', 1), ('qiu-xiang', '秋香', 1), ('qiu-xing', '球星', 1), ('quan-se', '权色', 1), ('re-sou', '热搜', 1), ('re-xue-yu-man', '热血欲漫', 1), ('ren-ti-shi-yan', '人体实验', 1), ('ren-wu-fan-che', '任务翻车', 1), ('ri-jiu-sheng-qing', '日久生情', 1), ('rou-yu', '肉欲', 1), ('ru-jiao', '乳交', 1), ('sai-che', '赛车', 1), ('san-guo', '三国', 1), ('sha-shou', '杀手', 1), ('shang-k', '商K', 1), ('shang-wei', '上位', 1), ('shang-zhan', '商战', 1), ('shen-ming-zu-qiu-da-zhan', '神明足球大战', 1), ('shen-ti-jiao-yi', '身体交易', 1), ('shen-wan-shan', '沈万山', 1), ('shen-yan', '沈砚', 1), ('sheng-dan-ye', '圣诞夜', 1), ('shi-jian', '时间', 1), ('shi-jian-men', '事件门', 1), ('shi-jie-bei', '世界杯', 1), ('shi-mu', '师母', 1), ('shi-tu', '师徒', 1), ('shi-you', '室友', 1), ('shu-ma-bao-bei', '数码宝贝', 1), ('shuang-chong-shen-fen', '双重身份', 1), ('shuang-yu', '双语', 1), ('si-da-cai-zi', '四大才子', 1), ('si-ji', '司机', 1), ('si-jiao', '私教', 1), ('te-si-la', '特斯拉', 1), ('ti-ye', '体液', 1), ('ti-yu-sheng', '体育生', 1), ('tian-cai-nan-zhu', '天才男主', 1), ('tian-nv-shou', '天女兽', 1), ('tie-shen', '贴身', 1), ('tong-ju', '同居', 1), ('tong-xing', '同性', 1), ('tou-jian', '偷奸', 1), ('tou-kui', '偷窥', 1), ('tou-zi', '投资', 1), ('wai-mai', '外卖', 1), ('wai-mai-xiao-ge', '外卖小哥', 1), ('wang-zhe-rong-yao', '王者荣耀', 1), ('wei-zhuang', '伪装', 1), ('wu-kong', '悟空', 1), ('wu-nv', '舞女', 1), ('xi-bu', '西部', 1), ('xi-tong-gu-zhang', '系统故障', 1), ('xian-yu', '闲鱼', 1), ('xiang-shui', '香水', 1), ('xie-zhen', '写真', 1), ('xing-gan', '性感', 1), ('xu-huan', '虚幻', 1), ('xue-jie', '学姐', 1), ('yao-nv', '妖女', 1), ('yi-sheng', '医生', 1), ('yi-wai-tiao-zhan', '意外挑战', 1), ('ying-he-ke-ji', '硬核科技', 1), ('yong-zhuang', '泳装', 1), ('you-jie-shi-zhong', '游街示众', 1), ('you-shi', '幼师', 1), ('yu-wang-chen-lun', '欲望沉沦', 1), ('yue-pai', '约拍', 1), ('yue-pao', '约炮', 1), ('zha-jing', '榨精', 1), ('zhai-dou', '宅斗', 1), ('zhan-shen', '战神', 1), ('zhen-dong-bang', '震动棒', 1), ('zhong-guo-shen-ming-vs-ying-xiong', '中国神明VS英雄', 1), ('zhu-fu', '主妇', 1), ('zhu-ren', '主人', 1), ('zhuang-ru-si-gou', '状如死狗', 1), ('zi-wei', '自慰', 1)]


class Spider(Spider):
    def __init__(self):
        self.host = "https://kuakeduanju.com"
        self.name = "夸克短剧"
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Linux; Android 12; Pixel 6) AppleWebKit/537.36 "
                          "(KHTML, like Gecko) Chrome/122.0 Mobile Safari/537.36",
            "Referer": self.host + "/drama",
        }
        self.session = requests.Session()
        self._meta = None       # (producers, tags) producers=[(id,name,count)]
        self._pic_cache = {}

    def init(self, extend=""):
        return True

    def getName(self):
        return self.name

    def isVideoFormat(self, url):
        return bool(url) and bool(re.search(
            r"\.(m3u8|mp4|flv|mkv|mpd|mov)(\?|#|$)", url, re.I))

    def manualVideoCheck(self):
        return False

    # ---------- 请求: 重试3次 + SSL降级 ----------
    def _req(self, url, timeout=12):
        for attempt in range(3):
            try:
                r = self.session.get(url, headers=self.headers, timeout=timeout)
                if r.status_code in (200, 206):
                    r.encoding = "utf-8"
                    return r
            except requests.exceptions.SSLError:
                try:
                    r = self.session.get(url, headers=self.headers,
                                         timeout=timeout, verify=False)
                    if r.status_code in (200, 206):
                        r.encoding = "utf-8"
                        return r
                except Exception:
                    pass
            except Exception:
                pass
            if attempt < 2:
                time.sleep(0.6 * (attempt + 1))
        return None

    def _get(self, url, timeout=12):
        r = self._req(url, timeout=timeout)
        return r.text if r is not None else ""

    # ---------- 分类元数据: 动态拉 /tags, 失败用兜底快照 ----------
    def _load_meta(self):
        if self._meta is not None:
            return self._meta
        producers, tags = [], []
        text = self._get(self.host + "/tags")
        if text:
            for pid, inner in re.findall(
                    r'href="/producer/(\d+)"[^>]*>(.*?)</a>', text, re.S):
                m = re.match(r"(.*)\s+(\d+)$", self._clean(inner))
                if m:
                    producers.append((pid, m.group(1), int(m.group(2))))
            for slug, inner in re.findall(
                    r'href="/tag/([^"]+)"[^>]*>(.*?)</a>', text, re.S):
                m = re.match(r"(.*)\s+(\d+)$", self._clean(inner))
                if m:
                    tags.append((slug, m.group(1), int(m.group(2))))
        if not producers:
            producers = list(_FALLBACK_PRODUCERS)
        if not tags:
            tags = list(_FALLBACK_TAGS)
        self._meta = (producers, tags)
        return self._meta

    @staticmethod
    def _clean(s):
        s = re.sub(r"<!--.*?-->", "", s or "", flags=re.S)
        s = re.sub(r"<[^>]+>", " ", s)
        return " ".join(_html.unescape(s).split())

    # ---------- 卡片解析(列表/排行/搜索共用) ----------
    def _items(self, text):
        out, seen = [], set()
        for m in re.finditer(
                r'<a[^>]+href="/drama/([A-Za-z0-9][^"/]*)"[^>]*>(.*?)</a>',
                text or "", re.S):
            slug, inner = m.group(1), m.group(2)
            if slug in seen or "<img" not in inner:
                continue
            img = re.search(r'<img[^>]+src="([^"]+)"[^>]*alt="([^"]*)"', inner)
            if not img:
                img = re.search(r'<img[^>]+alt="([^"]*)"[^>]*src="([^"]+)"', inner)
                if not img:
                    continue
                pic, title = img.group(2), img.group(1)
            else:
                pic, title = img.group(1), img.group(2)
            title = _html.unescape(title).strip()
            if not title:
                h3 = re.search(r"<h3[^>]*>(.*?)</h3>", inner, re.S)
                title = self._clean(h3.group(1)) if h3 else ""
            if not title:
                continue
            seen.add(slug)
            plain = self._clean(inner)
            remarks = []
            ep = re.search(r"(\d+)\s*集", plain)
            if ep:
                remarks.append("全%s集" % ep.group(1))
            if "VIP" in plain:
                remarks.append("VIP")
            elif "免费" in plain:
                remarks.append("免费")
            upd = re.search(r"更新于\s*(\S+)", plain)
            if upd:
                remarks.append(upd.group(1))
            out.append({
                "vod_id": slug,
                "vod_name": title,
                "vod_pic": urljoin(self.host + "/", _html.unescape(pic)),
                "vod_remarks": " · ".join(remarks),
            })
        return out

    def _pagecount(self, total, text, page):
        if total:
            return max(1, (int(total) + 23) // 24)
        return page + 1 if "下一页" in (text or "") else page

    # ---------- 入口 ----------
    def homeContent(self, filter=False):
        producers, tags = self._load_meta()
        classes = [
            {"type_id": "all", "type_name": "全部"},
            {"type_id": "ranking", "type_name": "排行榜"},
            {"type_id": "free", "type_name": "免费"},
            {"type_id": "vip", "type_name": "VIP"},
        ]
        for pid, pname, _c in producers:
            classes.append({"type_id": "producer:" + pid, "type_name": pname})
        tag_values = [{"n": "全部题材", "v": ""}] + [
            {"n": "%s(%d)" % (name, cnt), "v": slug}
            for slug, name, cnt in tags]
        filters = {}
        for tid in ("all", "free"):
            filters[tid] = [{"key": "tag", "name": "题材", "value": tag_values}]
        text = self._get(self.host + "/drama")
        items = self._items(text)
        if not items:  # 页面兜底: 首页卡片
            items = self._items(self._get(self.host + "/"))
        return {"class": classes, "filters": filters, "list": items}

    def homeVideoContent(self):
        try:
            text = self._get(self.host + "/drama")
            return {"list": self._items(text)}
        except Exception:
            return {"list": []}

    def categoryContent(self, tid, pg="1", filter=False, extend=None):
        page = int(pg) if str(pg).isdigit() and int(pg) > 0 else 1
        tid = str(tid or "all")
        ext = extend if isinstance(extend, dict) else {}
        tag = str(ext.get("tag") or "").strip()
        producers, tags = self._load_meta()
        total = None
        if tag and tid in ("all", "free"):
            url = "%s/tag/%s?page=%d" % (self.host, quote(tag), page)
            total = dict((s, c) for s, _n, c in tags).get(tag)
        elif tid == "ranking":
            url = self.host + "/ranking"
            text = self._get(url)
            return {"list": self._items(text), "page": 1, "pagecount": 1}
        elif tid in ("free", "vip"):
            url = "%s/drama?access=%s&page=%d" % (self.host, tid, page)
            total = sum(c for _i, _n, c in producers) if tid == "free" else 0
        elif tid.startswith("producer:"):
            pid = tid.split(":", 1)[1]
            url = "%s/producer/%s?page=%d" % (self.host, quote(pid), page)
            total = dict((i, c) for i, _n, c in producers).get(pid)
        else:
            url = "%s/drama?page=%d" % (self.host, page)
            total = sum(c for _i, _n, c in producers)
        text = self._get(url)
        items = self._items(text)
        if not items and page == 1 and tid == "all":
            items = self._items(self._get(self.host + "/"))
        return {"list": items, "page": page,
                "pagecount": self._pagecount(total, text, page)}

    def detailContent(self, ids):
        slug = str(ids[0]) if ids else ""
        text = self._get("%s/drama/%s" % (self.host, slug))
        title = ""
        h1 = re.search(r"<h1[^>]*>(.*?)</h1>", text, re.S)
        if h1:
            title = self._clean(h1.group(1))
        if not title:
            og = re.search(r'property="og:title"[^>]+content="([^"]+)"', text)
            title = _html.unescape(og.group(1)).split(" - ")[0] if og else slug
        pic = ""
        og = re.search(r'property="og:image"[^>]+content="([^"]+)"', text)
        if og:
            pic = _html.unescape(og.group(1))
        if not pic:
            m = re.search(r'posterUrl:"([^"]+)"', text)
            pic = m.group(1) if m else ""
        intro = ""
        m = re.search(r"剧情简介</h2><p[^>]*>(.*?)</p>", text, re.S)
        if m:
            intro = self._clean(m.group(1))
        producer = ""
        m = re.search(r'href="/producer/\d+"[^>]*>(.*?)</a>', text, re.S)
        if m:
            producer = self._clean(m.group(1))
        tag_names = [self._clean(x) for x in re.findall(
            r'href="/tag/[^"]+"[^>]*>(.*?)</a>', text, re.S)]
        # 选集: 优先 SSR 序列化 episodes(number/durationSec/access)
        eps, seen = [], set()
        for num, dur, access in re.findall(
                r'number:(\d+),title:"[^"]*",durationSec:(\d+),'
                r'coverUrl:(?:null|"[^"]*"),access:"(\w+)"', text):
            if num in seen:
                continue
            seen.add(num)
            label = "第%s集" % num
            if access != "free":
                label += " VIP锁定"
            if dur and int(dur) > 0:
                label += " %d:%02d" % (int(dur) // 60, int(dur) % 60)
            eps.append((int(num), "%s$%s|%s" % (label, slug, num)))
        if not eps:  # 兜底: 选集锚点
            for num, inner in re.findall(
                    r'href="/drama/%s/ep/(\d+)"[^>]*>(.*?)</a>'
                    % re.escape(slug), text, re.S):
                if num in seen:
                    continue
                seen.add(num)
                label = "第%s集" % num
                if "VIP" in self._clean(inner):
                    label += " VIP锁定"
                eps.append((int(num), "%s$%s|%s" % (label, slug, num)))
        eps.sort()
        remarks = "全%d集" % len(eps) if eps else ""
        if producer:
            remarks = (remarks + " · " + producer).strip(" ·")
        return {"list": [{
            "vod_id": slug,
            "vod_name": title,
            "vod_pic": pic,
            "vod_remarks": remarks,
            "vod_year": "",
            "vod_area": producer,
            "vod_content": intro,
            "vod_play_from": "夸克短剧",
            "vod_play_url": "#".join(e for _n, e in eps),
            "vod_tag": ",".join(tag_names),
        }]}

    def searchContent(self, key, quick=False, pg="1"):
        # 原站搜索一次回最多48部, 无分页
        text = self._get("%s/search?q=%s" % (self.host, quote(str(key or ""))))
        return {"list": self._items(text), "page": 1, "pagecount": 1}

    def playerContent(self, flag, id, vipFlags=None):
        raw = str(id or "")
        if "|" in raw:
            slug, num = raw.rsplit("|", 1)
        else:
            slug, num = raw, "1"
        ep_page = "%s/drama/%s/ep/%s" % (self.host, slug, num)
        text = self._get(ep_page, timeout=10)
        m = re.search(r'play:\$R\[\d+\]=\{url:"([^"]+)"', text or "")
        if not m:
            m = re.search(r'"url":"(https?://[^"]+\.(?:mp4|m3u8)[^"]*)"', text or "")
        if m:
            url = m.group(1).replace("\\/", "/")
            headers = dict(self.headers)
            headers["Referer"] = ep_page
            out = {"parse": 0, "url": url, "header": headers}
            if ".m3u8" not in url.lower() and "hls" in url.lower():
                out["format"] = "hls"
            return out
        # VIP锁定/取播失败: 回播放页兜底, 不干净失败
        return {"parse": 1, "url": ep_page, "header": dict(self.headers),
                "msg": "该集可能为VIP锁定或取播失败，已回原站播放页"}

    # ---------- localProxy(封面直连可用, 此为兜底代理) ----------
    @staticmethod
    def _norm_param(param):
        if isinstance(param, str):
            s = param.strip()
            if s.startswith("{"):
                try:
                    param = json.loads(s)
                except Exception:
                    param = {}
            else:
                param = parse_qs(s)
        if not isinstance(param, dict):
            return {}
        return {k: (v[0] if isinstance(v, (list, tuple)) and v else v)
                for k, v in param.items()}

    def localProxy(self, param):
        p = self._norm_param(param)
        if p.get("type") != "pic":
            return None
        u = p.get("u") or ""
        try:
            raw = base64.urlsafe_b64decode(
                u + "=" * (-len(u) % 4)).decode("utf-8")
        except Exception:
            raw = u
        if raw in self._pic_cache:
            return self._pic_cache[raw]
        r = self._req(raw, timeout=10)
        if r is None or not r.content:
            return [404, "text/plain", b"", {}]
        out = [200, r.headers.get("Content-Type", "image/webp"), r.content, {}]
        if len(self._pic_cache) < 200:
            self._pic_cache[raw] = out
        return out
