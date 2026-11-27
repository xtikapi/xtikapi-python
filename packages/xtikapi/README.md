# xtikapi

Official Python SDK (sync & async) for [XTikAPI](https://xtikapi.com) — 19 social media platforms, 229 normalized endpoints, pay per call ($0.002–$0.04).

```bash
pip install xtikapi
```

```python
from xtikapi import XTikClient

client = XTikClient(api_key="dk_your_key")
res = client.call("tiktok.videos.search", {"keyword": "ai agents"})
print(res["data"]["items"])
```

Full docs: [https://xtikapi.com/apis](https://xtikapi.com/apis)
