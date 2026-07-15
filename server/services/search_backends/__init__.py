"""China-accessible search backend implementations."""

from __future__ import annotations

from urllib.parse import urlparse


def infer_source_type_from_url(url: str) -> str:
    """Infer source_type_hint from URL domain.

    Used by collectors when the search backend returns mixed-domain results
    (e.g. Bing CN ignores ``site:`` operator).
    """
    domain = urlparse(url).hostname or ""
    _MAPPING: dict[str, str] = {
        "xiaohongshu.com": "xhs",
        "zhihu.com": "zhihu",
        "bilibili.com": "bilibili",
        "mafengwo.cn": "blog",
        "ctrip.com": "blog",
        "qyer.com": "blog",
        "douban.com": "blog",
        "weibo.com": "social",
        "toutiao.com": "blog",
        "sina.com.cn": "blog",
        "sohu.com": "blog",
        "163.com": "blog",
        "thepaper.cn": "blog",
        "dali.gov.cn": "official",
        "dalitravel.cn": "official",
    }
    for key, val in _MAPPING.items():
        if key in domain:
            return val
    return "blog"
