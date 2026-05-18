import os
import time
import random
import pandas as pd
from io import StringIO
import undetected_chromedriver as uc

CHROME_VERSION = 147
OUTPUT_FILE = "football_research_data_v3.csv"

# The 5 top European leagues and their FBref league IDs
LEAGUES = {
    "Premier League": "9",
    "La Liga": "12",
    "Bundesliga": "20",
    "Serie A": "11",
    "Ligue 1": "13"
}


def start_driver():
    options = uc.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument('--disable-blink-features=AutomationControlled')
    try:
        return uc.Chrome(options=options, version_main=CHROME_VERSION)
    except Exception:
        return None


def clean_columns(df):
    # Handle multi-level column headers from FBref tables
    if isinstance(df.columns, pd.MultiIndex):
        df.columns = df.columns.get_level_values(df.columns.nlevels - 1)
    # Remove duplicate columns
    df = df.loc[:, ~df.columns.duplicated()]
    return df


def get_league_data(name, l_id):
    driver = start_driver()
    if not driver:
        return None

    print(f"\n--- Scraping {name} ---")
    season = "2023-2024"
    try:
        # Step 1: Get player performance stats (goals, assists)
        driver.get(f"https://fbref.com/en/comps/{l_id}/{season}/stats/{season}-{name}-Stats")
        time.sleep(random.randint(25, 35))

        tables = pd.read_html(StringIO(driver.page_source))
        # Find the table that has Player and Goals columns
        df_stats = None
        for t in tables:
            t = clean_columns(t)
            if 'Player' in t.columns and 'Gls' in t.columns:
                df_stats = t[["Player", "Squad", "Pos", "Gls", "Ast"]]
                break

        if df_stats is None:
            print(f"Failed to find Stats table for {name}")
            return None

        # Step 2: Get player wage data
        driver.get(f"https://fbref.com/en/comps/{l_id}/{season}/wages/{season}-{name}-Wages")
        time.sleep(random.randint(25, 35))

        w_tables = pd.read_html(StringIO(driver.page_source))
        df_wages = None
        for wt in w_tables:
            wt = clean_columns(wt)
            # Find wage columns (Weekly, Annual)
            wage_cols = [c for c in wt.columns if any(x in str(c) for x in ['Wage', 'Annual', 'Weekly'])]
            if 'Player' in wt.columns and len(wage_cols) > 0:
                df_wages = wt[['Player'] + wage_cols]
                break

        if df_wages is None:
            print(f"Failed to find Wages table for {name}")
            return None

        # Step 3: Merge stats with wages on player name
        merged = pd.merge(df_stats, df_wages, on="Player", how="inner")
        merged["League"] = name
        return merged

    except Exception as e:
        print(f"Error in {name}: {e}")
        return None
    finally:
        driver.quit()


# Run the scraper for each league
results = []
for league, l_id in LEAGUES.items():
    data = get_league_data(league, l_id)
    if data is not None:
        results.append(data)
        print(f"Success! Captured {len(data)} players.")

    # Wait between leagues to avoid getting rate-limited
    if league != "Ligue 1":
        wait_time = random.randint(60, 90)
        print(f"Waiting {wait_time}s before next league...")
        time.sleep(wait_time)

if results:
    final_df = pd.concat(results, ignore_index=True)
    # Clean wage columns: keep only digits
    for col in final_df.columns:
        if 'Wage' in col or 'Annual' in col:
            final_df[col] = final_df[col].astype(str).str.replace(r'[^\d]', '', regex=True)
            final_df[col] = pd.to_numeric(final_df[col], errors='coerce')

    final_df.to_csv(OUTPUT_FILE, index=False, encoding="utf-8-sig")
    print(f"\nSaved {len(final_df)} rows to {OUTPUT_FILE}")
else:
    print("\nAll attempts failed. Try using a VPN or wait 2 hours before retrying.")
