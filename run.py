import argparse
import os
from sem_planner.config import load_config
from sem_planner.providers.llm_provider import LLMProvider
from sem_planner.providers.google_ads_provider import GoogleAdsProvider
from sem_planner.consolidator import consolidate_keywords
from sem_planner.evaluator import evaluate_keywords_and_adgroups
from sem_planner.outputs import write_deliverables

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--config", "-c", default="config.yaml")
    args = p.parse_args()

    cfg = load_config(args.config)
    os.makedirs(cfg["output_dir"], exist_ok=True)

    keywords = []
    if cfg["providers"].get("use_google_ads"):
        ga = GoogleAdsProvider(cfg)
        print("Getting keywords from Google Ads...")
        keywords += ga.get_keyword_ideas()

    llm = None
    if cfg["providers"].get("use_llm"):
        llm = LLMProvider(cfg)
        print("Generating/expanding keywords using LLM...")
        keywords += llm.generate_and_expand()

    print(f"Raw keywords collected: {len(keywords)}")
    master_list = consolidate_keywords(keywords, min_volume=500)
    print(f"After filtering (volume>=500): {len(master_list)}")

    adgroups, pmax_themes, shopping_bids = evaluate_keywords_and_adgroups(master_list, cfg, llm_provider=llm)
    write_deliverables(adgroups, pmax_themes, shopping_bids, cfg["output_dir"])
    print("Deliverables written to", cfg["output_dir"])

if __name__ == "__main__":
    main()
