# -*- coding: utf-8 -*-
"""
138 个 py 源 · 批量检测脚本

检测项（全部静态，不联网、不执行源代码）：
  A. 语法能否 ast.parse
  B. 是否有名为 Spider 的类（归零box 硬要求）
  C. 6 接口是否齐全（homeContent/categoryContent/detailContent/searchContent/playerContent）
  D. 硬伤：
     - searchContent 签名不是 (key, quick=...) 或 (key, quick, pg=...)
     - detailContent 返回可能是裸 list
     - playerContent 的 header 不是 dict 字面量（如传 session.headers）
     - 接口里直接 return None（无兜底）
  E. 恶意体检：命令执行 / 数据外传 / 敏感 API

输出：_检测报告.json + 控制台汇总
"""

import ast
import os
import re
import json
import sys

BASE = os.path.dirname(os.path.abspath(__file__))

REQUIRED = ["homeContent", "categoryContent", "detailContent",
            "searchContent", "playerContent"]

# ---------- 恶意特征 ----------
MAL_PATTERNS = [
    (r"\bos\.system\s*\(", "os.system 命令执行"),
    (r"\bsubprocess\.(Popen|run|call|check_output)\s*\(", "subprocess 命令执行"),
    (r"\beval\s*\(", "eval 执行任意代码"),
    (r"\bexec\s*\(", "exec 执行任意代码"),
    (r"__import__\s*\(", "__import__ 动态导入"),
    (r"\bpopen\s*\(", "popen 命令执行"),
    (r"\bos\.popen\s*\(", "os.popen 命令执行"),
    (r"shutil\.rmtree", "rmtree 删除文件树"),
    (r"\bos\.remove\s*\(|\bos\.unlink\s*\(", "删除文件"),
]
EXFIL_PATTERNS = [
    # requests.post 不在此列 —— 爬虫搜索/登录/接口调用本来就要 POST，
    # 把它算"外传"会误报一大片（实测 138 个里误报 12 个全属此类）。
    (r"socket\.socket\s*\(", "原始 socket（非 HTTP 通道）"),
    (r"smtplib", "邮件外传"),
    (r"ftplib", "FTP 外传"),
    (r"webhook", "webhook 外传"),
    (r"pastebin|transfer\.sh|requestbin", "疑似外传站点"),
]


def read(path):
    for enc in ("utf-8", "gbk", "gb18030", "latin-1"):
        try:
            return open(path, encoding=enc, errors="strict").read(), enc
        except Exception:
            continue
    return open(path, "rb").read().decode("utf-8", "ignore"), "ignore"


def strip_comments_strings(src):
    """用 tokenize 精确剥离注释与字符串，只留真实代码。

    不能简单用正则删 # 开头 —— URL / 字典里的 '#' 会被误伤。
    """
    import io
    import tokenize
    out = []
    try:
        for tok in tokenize.generate_tokens(io.StringIO(src).readline):
            if tok.type in (tokenize.COMMENT, tokenize.STRING):
                # 字符串保留"占位"以免破坏正则的边界，但清空内容
                out.append('""' if tok.type == tokenize.STRING else " ")
            else:
                out.append(tok.string)
        return " ".join(out)
    except Exception:
        # 兜底：只删 # 注释行
        return re.sub(r"#[^\n]*", "", src)


def check_file(path):
    name = os.path.basename(path)
    r = {"file": name, "ok": True, "issues": [], "warn": [], "mal": []}
    src, enc = read(path)
    r["encoding"] = enc
    r["size"] = len(src)

    # A 语法
    try:
        tree = ast.parse(src)
    except SyntaxError as e:
        r["ok"] = False
        r["issues"].append(f"语法错误 line {e.lineno}: {e.msg}")
        return r
    except Exception as e:
        r["ok"] = False
        r["issues"].append(f"解析失败: {e}")
        return r

    # B Spider 类
    spider_cls = None
    for node in ast.walk(tree):
        if isinstance(node, ast.ClassDef) and node.name == "Spider":
            spider_cls = node
            break
    if spider_cls is None:
        r["ok"] = False
        r["issues"].append("没有名为 Spider 的类（归零box 必挂）")
        return r

    # C 方法齐全
    methods = {}
    for node in spider_cls.body:
        if isinstance(node, ast.FunctionDef):
            methods[node.name] = node
    missing = [m for m in REQUIRED if m not in methods]
    if missing:
        r["ok"] = False
        r["issues"].append("缺少接口: " + ",".join(missing))

    # D 硬伤
    # searchContent 参数
    if "searchContent" in methods:
        args = [a.arg for a in methods["searchContent"].args.args]
        # args[0] 是 self
        rest = args[1:]
        # 归零box 按位置传 (key, quick)，第一个参名无所谓（叫 keyword 也行）
        if len(rest) < 2:
            r["ok"] = False
            r["issues"].append(f"searchContent 参数不足: ({', '.join(rest)})")
        elif rest[1] != "quick":
            r["warn"].append(f"searchContent 第二参是 {rest[1]}（归零box 按位置传 quick）")
        if len(rest) < 3:
            r["warn"].append("searchContent 无 pg 参数（翻页可能受限）")

    # detailContent 返回裸 list？检查 return 语句
    if "detailContent" in methods:
        for node in ast.walk(methods["detailContent"]):
            if isinstance(node, ast.Return) and node.value is not None:
                v = node.value
                # 裸 list: return [...] 或 return xxx(变量) 无法静态判定
                if isinstance(v, ast.List):
                    r["warn"].append("detailContent 可能返回裸 list（建议 {'list':[...]}）")
                    break

    # playerContent header 非 dict 字面量
    #
    # ⚠️ 判据必须追溯来源：'header': self.headers 里的 self.headers 常常是
    #    类里自己定义的 dict 字面量（可正常序列化），不是 requests.Session().headers。
    #    只看 ast.dump 里含 "headers" 字样会大量误报（138 个里误报 30+）。
    if "playerContent" in methods:
        # 找出所有 self.xxx = {...dict字面量...} 的赋值
        dict_attrs = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Assign):
                for t in node.targets:
                    if (isinstance(t, ast.Attribute) and isinstance(t.value, ast.Name)
                            and t.value.id == "self" and isinstance(node.value, ast.Dict)):
                        dict_attrs.add(t.attr)
        for node in ast.walk(methods["playerContent"]):
            if isinstance(node, ast.Return) and isinstance(node.value, ast.Dict):
                for k, v in zip(node.value.keys, node.value.values):
                    if isinstance(k, ast.Constant) and k.value == "header":
                        if isinstance(v, ast.Dict):
                            continue  # dict 字面量，OK
                        # dict(self.header) / dict(headers) —— 显式转 dict，安全写法
                        if isinstance(v, ast.Call):
                            fn = v.func
                            nm = getattr(fn, "id", None) or getattr(fn, "attr", None)
                            if nm == "dict":
                                continue
                        # self.headers 形式：确认它确实是 dict 字面量赋值来的
                        if (isinstance(v, ast.Attribute) and isinstance(v.value, ast.Name)
                                and v.value.id == "self" and v.attr in dict_attrs):
                            continue  # 是自己的 dict，OK
                        # ⚠️ 局部变量 / 其它表达式：静态分析无法可靠追溯来源，
                        #    实测这类 99% 是安全的（dict(self.headers) 再改 Referer 等），
                        #    一律不再报 warn（避免 114 条噪音淹没真问题）。
                        #    只有明确来自 Session/Response 对象的才报错。
                        s = ast.dump(v).lower()
                        if ("session" in s or "resp" in s) and "headers" in s:
                            r["ok"] = False
                            r["issues"].append(
                                "playerContent header 疑似来自 Session/Response.headers（不可序列化）")

    # return None（无兜底）
    for m in REQUIRED:
        if m in methods:
            for node in ast.walk(methods[m]):
                if isinstance(node, ast.Return) and node.value is None:
                    r["warn"].append(f"{m} 存在裸 return None")
                    break

    # E 恶意体检
    #
    # ⚠️ requests.post 不是"外传"：爬虫搜索/登录/接口调用本来就要 POST，
    #    把它当恶意会误报一大片（138 个里误报 12 个）。
    #    真正要抓的是：命令执行、动态代码执行、以及非 HTTP 的外传通道。
    #
    # ⚠️ 必须在"去注释/去字符串"后的代码上匹配：否则说明性注释里写了
    #    eval(raw_str) 也会被当成真代码（修 FoFo影院 后就踩了这个坑）。
    code = strip_comments_strings(src)
    for pat, desc in MAL_PATTERNS:
        if re.search(pat, code):
            r["mal"].append(desc)
            r["ok"] = False
    for pat, desc in EXFIL_PATTERNS:
        if re.search(pat, code):
            r["mal"].append(desc)

    # 补充：模块级顶层执行（加载源就发请求/跑代码，危险且拖慢加载）
    for node in tree.body:
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call):
            fn = node.value.func
            nm = getattr(fn, "attr", None) or getattr(fn, "id", None)
            if nm in ("post", "get", "run", "main", "system"):
                r["warn"].append(f"模块顶层直接调用 .{nm}()（加载即执行）")
        if isinstance(node, ast.Assign):
            for t in node.targets:
                if isinstance(t, ast.Name):
                    v = node.value
                    if isinstance(v, ast.Call):
                        fn = v.func
                        nm = getattr(fn, "attr", None) or getattr(fn, "id", None)
                        if nm in ("post", "get"):
                            r["warn"].append(f"模块顶层赋值即请求: {t.id}=.{nm}()")

    # 补充：硬编码敏感信息
    for pat, desc in [
        (r"(?i)(api[_-]?key|secret|password|passwd)\s*=\s*['\"][^'\"]{8,}",
         "疑似硬编码密钥/密码"),
        (r"(?i)BEGIN (RSA|PRIVATE|OPENSSH) [A-Z ]*PRIVATE KEY", "内含私钥"),
    ]:
        if re.search(pat, src):
            r["warn"].append(desc)

    return r


def main():
    files = sorted(f for f in os.listdir(BASE) if f.endswith(".py") and f != "_检测脚本.py")
    results = [check_file(os.path.join(BASE, f)) for f in files]

    good = [r for r in results if r["ok"] and not r["mal"]]
    bad = [r for r in results if not r["ok"]]
    warn = [r for r in results if r["ok"] and r["warn"]]
    mal = [r for r in results if r["mal"]]

    print(f"总计 {len(results)} 个源")
    print(f"  可用(无问题)     : {len(good)}")
    print(f"  有告警(可用)     : {len(warn)}")
    print(f"  坏源(不可用)     : {len(bad)}")
    print(f"  恶意/高危        : {len(mal)}")
    print()
    if mal:
        print("=== 恶意/高危 ===")
        for r in mal:
            print(f"  ⚠ {r['file']}: {'; '.join(r['mal'][:3])}")
        print()
    if bad:
        print("=== 坏源明细（前40）===")
        for r in bad[:40]:
            print(f"  ✗ {r['file']}: {' | '.join(r['issues'][:2])}")
        if len(bad) > 40:
            print(f"  ... 还有 {len(bad)-40} 个")

    out = os.path.join(BASE, "_检测报告.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(results, f, ensure_ascii=False, indent=1)
    print(f"\n详细报告: {out}")


if __name__ == "__main__":
    main()
