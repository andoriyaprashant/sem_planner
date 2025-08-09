import requests
from bs4 import BeautifulSoup

def fetch_site_text(url, timeout=8):
    try:
        r = requests.get(url, timeout=timeout, headers={"User-Agent":"sem-planner-bot"})
        r.raise_for_status()
        soup = BeautifulSoup(r.text, "html.parser")
        parts = []
        if soup.title: parts.append(soup.title.string)
        desc = soup.find("meta", attrs={"name":"description"})
        if desc and desc.get("content"): parts.append(desc["content"])
        for h in soup.find_all(["h1","h2"], limit=3): parts.append(h.get_text(strip=True))
        for p in soup.find_all("p", limit=3): parts.append(p.get_text(strip=True))
        return "\n\n".join([p for p in parts if p])
    except Exception as e:
        return ""
