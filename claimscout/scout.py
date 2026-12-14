"""ClaimScout pipeline: intent -> search -> fetch -> verify -> reply.

The pipeline is a pure function of the user's message plus injectable
search/fetch functions, so it can be unit-tested without the network
and run inside the uAgent handler without changes.
"""

import re

from .search import fetch_page_text, search_web
from .verify import verify_offer

CJK_RE = re.compile(r"[\u4e00-\u9fff]")

VPS_KEYWORDS = [
    "vps", "server", "cloud computer", "vm", "virtual machine",
    "vps", "服务器", "云电脑", "云主机", "云服务器",
]
AI_KEYWORDS = [
    "ai", "credit", "token", "llm", "gpt", "model api", "api key",
    "额度", "token", "模型", "算力",
]
REGION_KEYWORDS = {
    "europe": ["europe", "eu", "欧洲"],
    "us": ["us", "usa", "america", "美国"],
    "asia": ["asia", "亚洲", "日本", "新加坡", "韩国"],
    "global": ["global", "worldwide", "全球"],
}


def is_chinese(text: str) -> bool:
    return bool(CJK_RE.search(text))


def parse_intent(text: str) -> dict:
    lowered = text.lower()
    category = "other"
    if any(k in lowered for k in VPS_KEYWORDS):
        category = "vps"
    elif any(k in lowered for k in AI_KEYWORDS):
        category = "ai-credits"
    region = None
    for name, kws in REGION_KEYWORDS.items():
        if any(k in lowered for k in kws):
            region = name
            break
    return {"category": category, "region": region}


def build_search_query(intent: dict) -> str:
    # Keep queries short: long suffixes ("free tier 2026") flip Bing's
    # query understanding to unrelated verticals (verified 2026-12-14).
    if intent["category"] == "vps":
        q = "free VPS no credit card"
    elif intent["category"] == "ai-credits":
        q = "free AI API key"
    else:
        q = "free VPS no credit card"
    if intent["region"] == "europe":
        q += " Europe"
    elif intent["region"] == "us":
        q += " USA"
    elif intent["region"] == "asia":
        q += " Asia"
    return q


ALT_QUERIES = {
    "vps": "free VPS hosting no card",
    "ai-credits": "free LLM API key",
    "other": "free cloud server no card",
}

# A hit must mention the topic somewhere, otherwise it is off-topic
# noise (Bing intermittently answers "free ..." queries with games
# results from this egress IP — verified 2026-12-14).
RELEVANCE_KEYWORDS = {
    "vps": ["vps", "server", "cloud", "hosting", "virtual", "vm "],
    "ai-credits": ["ai", "llm", "api", "gpt", "model", "openai", "chatgpt"],
    "other": ["vps", "server", "cloud", "ai", "api", "hosting"],
}


def _relevant(intent: dict, hit: dict) -> bool:
    haystack = f"{hit['title']} {hit['url']} {hit['snippet']}".lower()
    return any(k in haystack for k in RELEVANCE_KEYWORDS[intent["category"]])


VERDICT_LABEL = {
    "en": {
        "free-no-card": "✅ Verified free, no card",
        "free-trial": "⚠️ Free trial / limited free period",
        "needs-card": "❌ Needs a card or payment",
        "unverified": "❓ Unverified — not enough evidence",
    },
    "zh": {
        "free-no-card": "✅ 已核实免费，无需绑卡",
        "free-trial": "⚠️ 免费试用 / 有限免费期",
        "needs-card": "❌ 需要绑卡或付费",
        "unverified": "❓ 未证实——页面证据不足",
    },
}


def format_reply(intent: dict, results: list, lang: str) -> str:
    labels = VERDICT_LABEL[lang]
    if lang == "zh":
        header = "🔍 ClaimScout 核实结果\n"
        if not results:
            return (
                header
                + "这次没搜到可核实的结果，可能是网络问题或关键词太窄。"
                  "换个说法再问我一次，比如「免费 VPS 欧洲」或「免费 AI 额度」。"
            )
        lines = [header]
        for i, r in enumerate(results, 1):
            lines.append(f"{i}. {r['title']}")
            lines.append(f"   {labels[r['verdict']]}")
            lines.append(f"   链接：{r['url']}")
            if r["evidence"]:
                lines.append(f"   证据：{'; '.join(r['evidence'])}")
            lines.append(f"   说明：{r['note']}")
        lines.append(
            "\n提醒：只认页面原文写明的免费/免卡；「未证实」的不建议直接领，"
            "先打开链接核对定价页。ClaimScout 不收钱、不绑卡。"
        )
        return "\n".join(lines)

    header = "🔍 ClaimScout verification results\n"
    if not results:
        return (
            header
            + "No verifiable results this time — the network may be down or "
              "the query too narrow. Try again, e.g. 'free VPS Europe' or "
              "'free AI credits'."
        )
    lines = [header]
    for i, r in enumerate(results, 1):
        lines.append(f"{i}. {r['title']}")
        lines.append(f"   {labels[r['verdict']]}")
        lines.append(f"   Link: {r['url']}")
        if r["evidence"]:
            lines.append(f"   Evidence: {'; '.join(r['evidence'])}")
        lines.append(f"   Note: {r['note']}")
    lines.append(
        "\nReminder: only offers whose own page states free / no-card count "
        "as verified. Check the pricing page before claiming anything "
        "marked unverified. ClaimScout never charges or asks for a card."
    )
    return "\n".join(lines)


def handle_query(text: str, search_fn=search_web, fetch_fn=fetch_page_text,
                 max_offers: int = 3) -> str:
    """Run one full scout pass and return the reply text."""
    lang = "zh" if is_chinese(text) else "en"
    intent = parse_intent(text)
    query = build_search_query(intent)
    hits = [h for h in search_fn(query, max_results=5) if _relevant(intent, h)]
    if not hits:
        # One retry with an alternate phrasing before admitting defeat.
        hits = [
            h
            for h in search_fn(ALT_QUERIES[intent["category"]], max_results=5)
            if _relevant(intent, h)
        ]
    results = []
    for hit in hits:
        page_text = fetch_fn(hit["url"])
        verdict = verify_offer(hit["title"], hit["url"], page_text, hit["snippet"])
        results.append(verdict)
        if len(results) >= max_offers:
            break
    return format_reply(intent, results, lang)
