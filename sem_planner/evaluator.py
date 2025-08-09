import math
from collections import defaultdict

COMP_MULT = {"LOW": 0.9, "MEDIUM": 1.0, "HIGH": 1.15}

def suggest_cpc_for_kw(kw, conversion_rate=0.02):
    low = float(kw.get('est_top_of_page_bid_low', 0.2))
    high = float(kw.get('est_top_of_page_bid_high', low * 1.3))
    baseline = (low + high) / 2.0
    comp = kw.get('competition', 'MEDIUM')
    mult = COMP_MULT.get(comp.upper(), 1.0)
    suggested_cpc = baseline * mult
    implied_cpa = suggested_cpc / conversion_rate if conversion_rate > 0 else None
    return round(suggested_cpc, 3), round(implied_cpa, 2)

def evaluate_keywords_and_adgroups(master_list, cfg, llm_provider=None):
    """
    Evaluate keywords to group into ad groups and generate PMax campaign themes.
    Also calculates Target CPC for Shopping = Target CPA × Conversion Rate.
    """
    adgroups = defaultdict(list)
    shopping_bids = []

    conv_rate = cfg.get("conversion_rate", 0.02)
    target_cpa = cfg.get("shopping_target_cpa", 50)  # USD

    for kw in master_list:
        k = kw['keyword']
        # Grouping heuristics
        if cfg.get('brand_website') and cfg['brand_website'].lower() in k.lower():
            grp = "Brand Terms"
        elif cfg.get('competitor_website') and any(part.lower() in k.lower() for part in cfg['competitor_website'].split()):
            grp = "Competitor Terms"
        elif any(loc.lower() in k.lower() for loc in cfg.get('locations', [])):
            grp = "Location-based Queries"
        elif len(k.split()) >= 4:
            grp = "Long-tail Informational Queries"
        else:
            grp = "Category Terms"

        suggested_cpc, implied_cpa = suggest_cpc_for_kw(kw, conv_rate)

        # Store profitability metrics from consolidator
        roas_score = kw.get("roas_score")
        profit_margin = kw.get("profit_margin")

        adgroups[grp].append({
            "keyword": k,
            "match_types": kw.get("match_types", ["phrase"]),
            "avg_monthly_searches": kw.get("est_monthly_searches"),
            "suggested_cpc": suggested_cpc,
            "implied_cpa": implied_cpa,
            "competition": kw.get("competition"),
            "roas_score": roas_score,
            "profit_margin": profit_margin
        })

        # Shopping logic with Target CPC
        if kw.get("intent", "transactional") == "transactional":
            target_cpc = round(target_cpa * conv_rate, 3)
            meets_target = suggested_cpc <= target_cpc
            reason = "Within Target CPC" if meets_target else f"Above Target CPC by {round(suggested_cpc - target_cpc, 3)}"

            shopping_bids.append({
                "keyword": k,
                "suggested_cpc": suggested_cpc,
                "target_cpc": target_cpc,
                "meets_target": meets_target,
                "reason": reason,
                "implied_cpa": implied_cpa,
                "avg_monthly_searches": kw.get("est_monthly_searches"),
                "roas_score": roas_score,
                "profit_margin": profit_margin
            })


    if llm_provider is not None:
        try:
            pmax_themes = llm_provider.generate_pmax_themes(master_list)
        except Exception as e:
            print("Error generating PMax themes from LLM:", e)
            pmax_themes = None
    else:
        pmax_themes = None

    if not pmax_themes:
        pmax_themes = defaultdict(list)
        for kw in master_list:
            theme = " ".join(kw['keyword'].split()[:2]).title()
            pmax_themes[theme].append(kw['keyword'])

    return adgroups, pmax_themes, shopping_bids
