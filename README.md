# SEM Planner – Structured Search, Shopping & PMax Campaign Builder

## Objective
This project builds a **structured SEM plan** using:
- **Search Campaigns**
- **Shopping Campaigns**
- **Performance Max (PMax)** campaigns

It leverages:
- The **brand’s online presence**
- **Competitor insights**
- Keyword data from **Google Keyword Planner** (or LLM simulation)

Where possible, Large Language Models (LLMs) are used to enrich keyword themes and asset group ideas.

##  Steps Implemented

### **Step 1 – Input Collection (Done)**
- Reads from `config.yaml`:
  - Brand Website
  - Competitor Website
  - Service Locations
  - Budgets for Shopping, Search, PMax
  - Conversion Rate
  - Currency
  - Minimum Search Volume
 
### **Step 2 – Keyword Discovery (Done)**
- If **Google Keyword Planner API** is available:  
  Fetches keywords from:
  - Seed keywords based on brand products/services
  - Competitor landing page content  
- If not:  
  Simulates keyword data using LLM & heuristics.

### **Step 3 – Keyword Consolidation & Filtering (Done)**
- Merges keyword ideas from multiple sources.
- Removes duplicates.
- Filters out keywords with:
  - Search volume `< min_search_volume` (default 500)

### **Step 4 – Keyword Evaluation (Done)**
- Evaluates keywords using:
  - Average Monthly Searches
  - Top of Page Bid (Low & High)
  - Competition Level
- Prioritizes keywords that are:
  - High search volume
  - Reasonable CPC vs budget
  - Medium/High commercial intent


## Deliverables

### **1. Keyword List Grouped by Ad Groups (Search Campaign) (Done)**
- File: `outputs/deliverable_search_adgroups.csv`
- Groups:
  - Brand Terms
  - Category Terms
  - Competitor Terms
  - Location-based Queries
  - Long-Tail Informational Queries
- Each keyword includes:
  - Suggested Match Type (Broad, Phrase, Exact)
  - Suggested CPC range

### **2. Search Themes for Performance Max Campaign (Partially Done)**
- File: `outputs/deliverable_pmax_themes.json`
- Current status:
  - **Product Category Themes** are generated, but often contain generic names (for ex- `"Product Buy"`, `"Brand Price"`) instead of rich, marketable themes like `"Vegan Protein Powder"`.
  - **Use-case Based Themes**, **Demographic Themes**, and **Seasonal/Event-Based Themes** are **empty**.
  - The logic currently groups keywords based on basic matches, not deeper semantic clustering.

### **3. Suggested CPC Bids for Manual Shopping Campaign (Done)**
- File: `outputs/deliverable_shopping_bids.csv`
- Based on:
  - Top of Page Bid (Low & High)
  - Competition Level
  - Budget allocation
  - **Formula:** `Target CPC = Target CPA × Conversion Rate`
- Prioritizes **high-converting, high-volume products** with profitable CPC bids.

## Installation

```bash
git clone https://github.com/andoriyaprashant/sem_planner.git
cd sem_planner
pip install -r requirements.txt
```
# Set your OpenAI API key (PowerShell)
```bash
$env:OPENAI_API_KEY="sk..................."
```

## Usage

The `config.yaml` file is already pre filled with data for:
- Brand website: **Nike**
- Competitor website: **Adidas**
- Service locations: **New York, Los Angeles, Chicago**
- Campaign budgets and performance assumptions

Current `config.yaml` content:
```yaml
brand_website: "https://www.nike.com"
competitor_website: "https://www.adidas.com"

service_locations:
  - "New York"
  - "Los Angeles"
  - "Chicago"

budgets:
  shopping_ads: 5000
  search_ads: 3000
  pmax_ads: 2000

target_cpa_usd: 25
conversion_rate: 0.02
revenue_per_conversion: 120
min_roas: 1.5
min_search_volume: 500

currency: "USD"

providers:
  use_google_ads: false
  use_llm: true

output_dir: "outputs"
```

## To run the project:

```bash
python run.py --config config.yaml
```

## All generated files will be stored in the outputs/ folder.

