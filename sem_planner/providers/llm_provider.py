import os
import json
import time
import requests

from sem_planner.utils import fetch_site_text

SYSTEM_PROMPT = """
You are an intelligent assistant that produces JSON lists of keyword idea objects.
Each object must have the fields:
- keyword (string)
- intent ("transactional"|"informational"|"navigational")
- match_types (list of strings like "exact","phrase","broad")
- est_monthly_searches (integer)
- est_top_of_page_bid_low (float in USD)
- est_top_of_page_bid_high (float in USD)
- competition ("LOW"|"MEDIUM"|"HIGH")
Return ONLY a JSON array (no extra explanation).
Be conservative and realistic in search volume and CPC estimates.
"""

OPENROUTER_KEY = os.getenv("OPENROUTER_API_KEY")
OPENROUTER_URL = os.getenv("OPENROUTER_URL", "https://api.openrouter.ai/v1/chat/completions")
OPENAI_KEY = os.getenv("OPENAI_API_KEY")


class LLMProvider:
    def __init__(self, cfg):
        self.cfg = cfg

    def _call_openrouter(self, prompt, max_tokens=800, model="gpt-4o-mini"):
        """
        Call OpenRouter's chat completions endpoint.
        """
        headers = {
            "Authorization": f"Bearer {OPENROUTER_KEY}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.2,
            "max_tokens": max_tokens
        }
        resp = requests.post(OPENROUTER_URL, headers=headers, json=payload, timeout=60)
        resp.raise_for_status()
        j = resp.json()
        try:
            return j["choices"][0]["message"]["content"]
        except Exception:
            return j["choices"][0]["text"]

    def _call_openai_client(self, prompt, max_tokens=800, model="gpt-4o-mini"):
        """
        Use OpenAI python client if available (this assumes you previously set client = OpenAI(...)).
        We do a lightweight import here to avoid hard dependency.
        """
        try:
            from openai import OpenAI
        except Exception as e:
            raise RuntimeError("OpenAI python client not installed or unavailable") from e

        client = OpenAI(api_key=OPENAI_KEY)
        resp = client.chat.completions.create(
            model=model,
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt}
            ],
            temperature=0.2,
            max_tokens=max_tokens
        )
        return resp.choices[0].message.content

    def _mock_response_for_seed(self, seed):
        """
        Deterministic mock expansion for offline testing. Returns a JSON string
        containing 8 keyword objects for the given seed.
        """
        seed_terms = [
            f"{seed} buy online",
            f"{seed} price",
            f"{seed} near me",
            f"{seed} best review",
            f"{seed} coupon",
            f"{seed} comparison",
            f"{seed} features",
            f"{seed} official store",
        ]
        arr = []
        base_search = 2000
        for i, term in enumerate(seed_terms):
            searches = max(600, base_search - i * 150) 
            low = round(0.3 + i * 0.1, 2)
            high = round(low * 1.4, 2)
            comp = ["LOW", "MEDIUM", "HIGH"][i % 3]
            intent = "transactional" if "buy" in term or "price" in term or "coupon" in term else "informational"
            arr.append({
                "keyword": term,
                "intent": intent,
                "match_types": ["exact", "phrase"],
                "est_monthly_searches": searches,
                "est_top_of_page_bid_low": low,
                "est_top_of_page_bid_high": high,
                "competition": comp
            })
        return json.dumps(arr)

    def _call_llm(self, prompt, max_tokens=800):
        """
        Choose provider based on env vars:
        - If OPENROUTER_API_KEY set -> call OpenRouter
        - Else if OPENAI_API_KEY set -> call OpenAI
        - Else -> return a deterministic mock (no network)
        """
        if OPENROUTER_KEY:
            return self._call_openrouter(prompt, max_tokens=max_tokens)
        elif OPENAI_KEY:
            return self._call_openai_client(prompt, max_tokens=max_tokens)
        else:
            if "Give me 10 concise seed keywords" in prompt:
                seeds = ["product", "brand", "buy product", "product review", "best product", "product price", "product near me", "product features", "cheap product", "compare product"]
                return ", ".join(seeds)
            # if the prompt contains Seed keyword: extract the seed and return mock JSON for that.
            if "Seed keyword:" in prompt:
                # crude extraction
                start = prompt.find('Seed keyword:')
                first_line = prompt[start: start + 200]
                # attempt to parse between quotes
                import re
                m = re.search(r'Seed keyword:\s*"(.*?)"', prompt)
                seed = m.group(1) if m else "product"
                return self._mock_response_for_seed(seed)
            return "[]"

    def generate_and_expand(self):
        """
        Main function used by the rest of the pipeline. Returns a list of keyword dicts.
        """
        brand_text = fetch_site_text(self.cfg.get("brand_website", "")) or ""
        competitor_text = fetch_site_text(self.cfg.get("competitor_website", "")) or ""

        # 1) 10 seed keywords (comma separated)
        seed_prompt = f"""
Brand website content:
{brand_text[:3000]}

Competitor site content:
{competitor_text[:3000]}

Give me 10 concise seed keywords (comma separated) that best describe product/service offerings.
Also produce a short one-line description of user's core offering.
Respond ONLY as: comma separated keywords on a single line.
"""
        seeds_raw = self._call_llm(seed_prompt, max_tokens=200)
        # Attempt to parse seeds_raw robustly
        try:
            seeds = [s.strip() for s in seeds_raw.replace("\n", ",").split(",") if s.strip()]
        except Exception:
            seeds = seeds_raw.split()

        all_ideas = []
        for seed in seeds[:10]:
            prompt = f"""
Seed keyword: "{seed}"
Brand: {self.cfg.get('brand_website')}
Competitor: {self.cfg.get('competitor_website')}
Locations: {self.cfg.get('locations')}

Produce a JSON array of 8 keyword objects related to "{seed}".
Follow the JSON schema exactly as system prompt described earlier.
Provide numeric estimates (round to integer for searches and 2-decimal USD for bids).
"""
            try:
                content = self._call_llm(prompt, max_tokens=800)
                data = json.loads(content)
                for kw in data:
                    kw['source_seed'] = seed
                    all_ideas.append(kw)
            except Exception as e:
                print("LLM parse error for seed", seed, e)
        return all_ideas

    def generate_pmax_themes(self, keywords):
        """
        Given a list of keyword dicts, prompt the LLM to group them into
        Search Themes for Performance Max Campaign:
        - Product Category Themes
        - Use-case Based Themes
        - Demographic Themes
        - Seasonal/Event-Based Themes

        Returns a dict of theme categories mapping to lists of themes (each theme is a list of keywords).
        """
        # Prepare a short keyword list summary for prompt
        sample_kw = [kw['keyword'] for kw in keywords[:30]]
        prompt = f"""
    Given the following keywords extracted for an SEM campaign:

    {', '.join(sample_kw)}

    Group these keywords into Search Themes suitable for a Performance Max Campaign.
    Use the following theme categories:
    1. Product Category Themes
    2. Use-case Based Themes
    3. Demographic Themes
    4. Seasonal/Event-Based Themes

    For each category, provide a JSON list of theme names, each containing relevant keywords.

    Respond ONLY with JSON in this format:

    {{
    "Product Category Themes": {{
        "theme_name_1": [list of keywords],
        "theme_name_2": [list of keywords]
    }},
    "Use-case Based Themes": {{
        "theme_name_1": [list of keywords]
    }},
    "Demographic Themes": {{
        "theme_name_1": [list of keywords]
    }},
    "Seasonal/Event-Based Themes": {{
        "theme_name_1": [list of keywords]
    }}
    }}

    Be concise and group keywords logically.
    """
        content = self._call_llm(prompt, max_tokens=800)
        try:
            themes = json.loads(content)
        except Exception as e:
            print("Error parsing PMax themes JSON from LLM:", e)
            themes = {}
        return themes