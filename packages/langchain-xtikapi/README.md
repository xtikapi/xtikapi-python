# langchain-xtikapi

LangChain / LangGraph tools for [XTikAPI](https://xtikapi.com) — discover and call 229 social media endpoints across 19 platforms.

```bash
pip install langchain-xtikapi
```

```python
from langchain_xtikapi import XTikAPIToolkit

toolkit = XTikAPIToolkit(api_key="dk_your_key")
tools = toolkit.get_tools()
```
