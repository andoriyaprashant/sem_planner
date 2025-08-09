import pandas as pd

def consolidate_keywords(list_of_kw_objs, min_volume=500, min_roas=1.5, avg_order_value=100, conv_rate=0.02):
    """
    Consolidate keywords, filter by volume AND profitability (ROAS).
    ROAS = (Revenue per conversion) / CPC
    Only keep keywords with ROAS >= min_roas.
    """
    df = pd.DataFrame(list_of_kw_objs)
    df['est_monthly_searches'] = pd.to_numeric(df.get('est_monthly_searches', 0))

    # midpoint CPC estimate for ROAS calculation
    df['est_top_of_page_bid_low'] = pd.to_numeric(df.get('est_top_of_page_bid_low', 0.2))
    df['est_top_of_page_bid_high'] = pd.to_numeric(df.get('est_top_of_page_bid_high', df['est_top_of_page_bid_low'] * 1.3))
    df['avg_cpc_est'] = (df['est_top_of_page_bid_low'] + df['est_top_of_page_bid_high']) / 2.0

    # Revenue per click = AOV * Conversion Rate
    df['rev_per_click'] = avg_order_value * conv_rate
    df['roas_score'] = df['rev_per_click'] / df['avg_cpc_est']

    # Profit margin = revenue per click - CPC
    df['profit_margin'] = df['rev_per_click'] - df['avg_cpc_est']

    # Deduplicate by keeping highest volume
    df = df.sort_values('est_monthly_searches', ascending=False)
    df = df.drop_duplicates(subset=['keyword'])

    # Filter by volume AND ROAS
    df = df[(df['est_monthly_searches'] >= min_volume) & (df['roas_score'] >= min_roas)]

    return df.to_dict(orient='records')
