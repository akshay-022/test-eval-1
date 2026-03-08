"""Check robots.txt AI bot rules, login walls, and basic accessibility."""

import requests
from urllib.parse import urljoin

AI_BOTS = ["GPTBot", "ClaudeBot", "PerplexityBot", "Google-Extended"]


def check_robots_txt(base_url):
    """Parse robots.txt and check which AI bots are allowed/blocked."""
    robots_url = urljoin(base_url, "/robots.txt")
    resp = requests.get(robots_url, timeout=10)
    if resp.status_code != 200:
        return {"accessible": False, "blocked_bots": [], "allowed_bots": AI_BOTS}

    text = resp.text.lower()
    blocked = []
    for bot in AI_BOTS:
        # Simple check: look for user-agent + disallow pattern
        bot_lower = bot.lower()
        if bot_lower in text:
            # Find the section for this bot and check for disallow
            idx = text.index(bot_lower)
            section = text[idx:idx + 200]
            if "disallow: /" in section:
                blocked.append(bot)

    allowed = [b for b in AI_BOTS if b not in blocked]
    return {"accessible": True, "blocked_bots": blocked, "allowed_bots": allowed}


def check_login_wall(html):
    """Basic check for login/paywall signals in HTML."""
    signals = ["sign in to view", "login to continue", "subscribe to read",
               "paywall", "members only", "create an account to"]
    html_lower = html.lower()
    found = [s for s in signals if s in html_lower]
    return {"has_wall": len(found) > 0, "signals_found": found}


def score_crawlability(url, html):
    """Score crawlability 0-100 for a given URL and its HTML."""
    robots = check_robots_txt(url)
    wall = check_login_wall(html)

    score = 100
    # Penalize for each blocked AI bot (-15 each)
    score -= len(robots["blocked_bots"]) * 15
    # Penalize for login/paywall (-30)
    if wall["has_wall"]:
        score -= 30
    # Penalize if robots.txt not accessible (-10)
    if not robots["accessible"]:
        score -= 10

    score = max(0, min(100, score))
    return {
        "score": score,
        "details": {
            "robots": robots,
            "login_wall": wall,
        },
    }
