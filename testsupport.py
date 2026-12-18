"""পরীক্ষার সাহায্যকারী: aiogram/aiohttp ইনস্টল না থাকলে ছোট নকল মডিউল বসায়।
আসল সার্ভারে (requirements.txt ইনস্টল থাকলে) আসল প্যাকেজই ব্যবহার হয়; এটি কিছুই বদলায় না।
প্রতিটি টেস্ট ফাইলের শুরুতে `import testsupport` দিন।"""
import os
import sys
import types

os.environ.setdefault("DB_PATH", ":memory:")
os.environ.setdefault("BOT_TOKEN", "123456:AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA")
os.environ.setdefault("ADMIN_ID", "1")

import test_promo  # noqa: E402,F401  (aiogram না থাকলে নকল aiogram বসায়)

try:
    import aiohttp  # noqa: F401
except ImportError:
    class _Response:
        def __init__(self, *a, text="", status=200, **k):
            self.text, self.status = text, status

    class _Dummy:
        def __init__(self, *a, **k): pass
        def __getattr__(self, name): return _Dummy()
        def __call__(self, *a, **k): return _Dummy()

    web = types.ModuleType("aiohttp.web")
    web.Response = _Response
    for _name in ("Application", "AppRunner", "TCPSite", "Request", "RouteTableDef"):
        setattr(web, _name, _Dummy)
    aio = types.ModuleType("aiohttp")
    aio.web = web
    aio.ClientSession = aio.ClientTimeout = _Dummy
    sys.modules["aiohttp"], sys.modules["aiohttp.web"] = aio, web
