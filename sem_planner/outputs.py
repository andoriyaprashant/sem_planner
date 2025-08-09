import os, json
import pandas as pd

def classify_pmax_themes(raw_themes):
    """
    Map raw LLM keyword clusters into the 4 required theme categories.
    """
    structured = {
        "Product Category Themes": [],
        "Use-case Based Themes": [],
        "Demographic Themes": [],
        "Seasonal/Event-Based Themes": []
    }

    for theme_name, keywords in raw_themes.items():
        t_lower = theme_name.lower()

        # Simple keyword heuristics for classification
        if any(word in t_lower for word in ["shoe", "shirt", "jacket", "product", "category", "buy", "brand", "price", "review", "features", "official store"]):
            structured["Product Category Themes"].append({"theme": theme_name, "keywords": keywords})

        elif any(word in t_lower for word in ["compare", "cheap", "best", "deal", "coupon"]):
            structured["Use-case Based Themes"].append({"theme": theme_name, "keywords": keywords})

        elif any(word in t_lower for word in ["for men", "for women", "kids", "professionals", "athletes"]):
            structured["Demographic Themes"].append({"theme": theme_name, "keywords": keywords})

        elif any(word in t_lower for word in ["summer", "winter", "holiday", "back to school", "sale", "christmas", "event"]):
            structured["Seasonal/Event-Based Themes"].append({"theme": theme_name, "keywords": keywords})

        else:
            # Default bucket — put in Product Category if nothing matches
            structured["Product Category Themes"].append({"theme": theme_name, "keywords": keywords})

    return structured


def write_deliverables(adgroups, pmax_themes, shopping_bids, outdir):
    # 1) Search ad groups CSV with ROAS/profitability
    rows = []
    for grp, kws in adgroups.items():
        for k in kws:
            rows.append({
                "ad_group": grp,
                "keyword": k["keyword"],
                "match_types": "|".join(k["match_types"]),
                "avg_monthly_searches": k["avg_monthly_searches"],
                "suggested_cpc": k["suggested_cpc"],
                "implied_cpa": k["implied_cpa"],
                "competition": k["competition"],
                "roas_score": k.get("roas_score"),
                "profit_margin": k.get("profit_margin")
            })
    pd.DataFrame(rows).to_csv(os.path.join(outdir, "deliverable_search_adgroups.csv"), index=False)

    # 2) PMax themes — restructured into 4 categories
    structured_themes = classify_pmax_themes(pmax_themes)
    with open(os.path.join(outdir, "deliverable_pmax_themes.json"), "w") as f:
        json.dump(structured_themes, f, indent=2)

    # 3) Shopping bids with Target CPC
    pd.DataFrame(shopping_bids).to_csv(os.path.join(outdir, "deliverable_shopping_bids.csv"), index=False)
