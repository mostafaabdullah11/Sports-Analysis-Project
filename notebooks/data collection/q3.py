import os
import time
import random
from io import StringIO
import pandas as pd
import undetected_chromedriver as uc
from selenium.webdriver.common.by import By

CHROME_VERSION = 147
AGE_OUTPUT_FILE = "team_age_performance_data_1000.csv"

# The 5 top European leagues (FBref IDs: 9=EPL, 12=La Liga, 20=Bundesliga, 11=Serie A, 13=Ligue 1)
LEAGUES = [9, 12, 20, 11, 13]

# Scrape many seasons to reach 1000+ records
SEASONS = [f"{y}-{y + 1}" for y in range(2010, 2025)]


def start_driver():
    options = uc.ChromeOptions()
    options.add_argument("--start-maximized")
    options.add_argument("--disable-dev-shm-usage")
    options.add_argument("--no-sandbox")
    return uc.Chrome(options=options, version_main=CHROME_VERSION)


def get_already_scraped():
    # Load previously collected (league, season) pairs to avoid duplicates
    if os.path.exists(AGE_OUTPUT_FILE):
        df = pd.read_csv(AGE_OUTPUT_FILE)
        return set(zip(df['League_ID'], df['Season']))
    return set()


scraped_pairs = get_already_scraped()

for league_id in LEAGUES:
    for season in SEASONS:
        # Skip if already collected
        if (league_id, season) in scraped_pairs:
            continue

        print(f"\n--- Scraping League {league_id} | Season {season} ---")
        # Open a new browser for each season to avoid crashes
        driver = start_driver()

        try:
            url = f"https://fbref.com/en/comps/{league_id}/{season}/{season}-Stats"
            driver.get(url)
            time.sleep(random.randint(15, 20))

            # Get the league standings table (has Pts column)
            tables = pd.read_html(StringIO(driver.page_source))
            df_rank = next(t for t in tables if 'Pts' in t.columns and 'Squad' in t.columns)

            # Get the squad age table by its HTML id
            try:
                age_table_html = driver.find_element(By.ID, "stats_squads_standard_for").get_attribute('outerHTML')
                df_age = pd.read_html(StringIO(age_table_html))[0]
            except Exception:
                df_age = next(t for t in tables if 'Age' in str(t.columns) and 'Squad' in t.columns)

            # Flatten multi-level column headers if present
            if isinstance(df_age.columns, pd.MultiIndex):
                df_age.columns = df_age.columns.get_level_values(-1)
            if isinstance(df_rank.columns, pd.MultiIndex):
                df_rank.columns = df_rank.columns.get_level_values(-1)

            # Keep only the columns we need
            df_age_clean = df_age[['Squad', 'Age']].copy()
            df_rank_clean = df_rank[['Rk', 'Squad', 'Pts']].copy()

            # Merge age and standings on team name
            merged = pd.merge(df_age_clean, df_rank_clean, on="Squad")
            merged["Season"] = season
            merged["League_ID"] = league_id

            # Append to output file
            file_exists = os.path.exists(AGE_OUTPUT_FILE)
            merged.to_csv(AGE_OUTPUT_FILE, mode='a', header=not file_exists, index=False, encoding="utf-8-sig")

            print(f"Saved {len(merged)} teams. Total now: {len(pd.read_csv(AGE_OUTPUT_FILE))}")

        except Exception as e:
            print(f"Error in {season}: {e}")

        finally:
            driver.quit()  # Always close the browser after each season
            time.sleep(5)

print(f"\nDone! Data saved in: {AGE_OUTPUT_FILE}")
