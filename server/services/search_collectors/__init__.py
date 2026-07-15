"""Search collector sub-package.

Each collector handles searching a specific public platform
and returning ``StructuredSearchResult`` objects ready for the mapper.
"""

from services.search_collectors.xiaohongshu_search_collector import (
    XiaohongshuSearchCollector,
    XiaohongshuSearchError,
)
from services.search_collectors.zhihu_search_collector import (
    ZhihuSearchCollector,
    ZhihuSearchError,
)
from services.search_collectors.bili_search_collector import (
    BiliSearchCollector,
    BiliSearchError,
)

__all__ = [
    "XiaohongshuSearchCollector",
    "XiaohongshuSearchError",
    "ZhihuSearchCollector",
    "ZhihuSearchError",
    "BiliSearchCollector",
    "BiliSearchError",
]
