import yaml
def load_config(path="config.yaml"):
    with open(path) as f:
        cfg = yaml.safe_load(f)
    cfg.setdefault("conversion_rate", 0.02)
    cfg.setdefault("providers", {"use_google_ads": False, "use_llm": True})
    cfg.setdefault("output_dir", "outputs")
    return cfg
