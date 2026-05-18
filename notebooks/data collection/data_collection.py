import os
import time
from io import StringIO

import pandas as pd
from bs4 import BeautifulSoup
import undetected_chromedriver as uc
from selenium.common.exceptions import InvalidSessionIdException, WebDriverException


CHROME_VERSION = 147
OUTPUT_FILE = "football_possession_dataset.csv"

SEASONS = [
    "2022-2023",
    "2023-2024",
    "2024-2025"
]


def start_driver():
    options = uc.ChromeOptions()
    options.add_argument("--start-maximized")
    return uc.Chrome(options=options, version_main=CHROME_VERSION)


def save_row(row):
    df_row = pd.DataFrame([row])
    file_exists = os.path.exists(OUTPUT_FILE)

    df_row.to_csv(
        OUTPUT_FILE,
        mode="a",
        header=not file_exists,
        index=False,
        encoding="utf-8-sig"
    )


driver = start_driver()


for season in SEASONS:
    print(f"\nScraping season: {season}")

    schedule_url = f"https://fbref.com/en/comps/9/{season}/schedule/{season}-Premier-League-Scores-and-Fixtures"

    try:
        driver.get(schedule_url)
    except Exception:
        driver = start_driver()
        driver.get(schedule_url)

    time.sleep(12)

    html = driver.page_source
    tables = pd.read_html(StringIO(html))

    schedule = None
    for table in tables:
        if "Home" in table.columns and "Away" in table.columns and "Score" in table.columns:
            schedule = table
            break

    if schedule is None:
        print("No schedule found:", season)
        continue

    schedule = schedule.dropna(subset=["Score"])  # Data preprocessing " 56% " → 56.0
    schedule = schedule[["Date", "Home", "Score", "Away"]].reset_index(drop=True)

    soup = BeautifulSoup(html, "html.parser")

    links = []
    for a in soup.find_all("a"):
        if a.text.strip() == "Match Report":
            href = a.get("href")
            if href:
                links.append("https://fbref.com" + href)

    max_matches = min(len(schedule), len(links))
    print("Match links found:", max_matches)

    for i in range(max_matches):
        link = links[i]

        try:
            driver.get(link)
            time.sleep(7)

            match_html = driver.page_source
            match_tables = pd.read_html(StringIO(match_html))

            possession_table = None
            for table in match_tables:
                if "Possession" in table.to_string():
                    possession_table = table
                    break

            if possession_table is None:
                print("No possession table:", link)
                continue

            home_possession = float(str(possession_table.iloc[0, 0]).replace("%", "").strip())
            away_possession = float(str(possession_table.iloc[0, 1]).replace("%", "").strip())

            row = schedule.iloc[i]
            score = str(row["Score"])

            if "–" in score:
                parts = score.split("–")
            elif "-" in score:
                parts = score.split("-")
            else:
                print("Bad score:", score)
                continue

            home_goals = int(parts[0].strip())
            away_goals = int(parts[1].strip())

            if home_goals > away_goals:
                result = "Home Win"
            elif home_goals < away_goals:
                result = "Away Win"
            else:
                result = "Draw"

            data_row = {
                "season": season,
                "date": row["Date"],
                "home_team": row["Home"],
                "away_team": row["Away"],
                "home_goals": home_goals,
                "away_goals": away_goals,
                "home_possession": home_possession,
                "away_possession": away_possession,
                "possession_diff": home_possession - away_possession,
                "goal_diff": home_goals - away_goals,
                "result": result,
                "match_link": link
            }

            save_row(data_row)

            print(f"{season} | {i + 1}/{max_matches} saved")

        except (InvalidSessionIdException, WebDriverException):
            print("Browser crashed. Restarting...")
            try:
                driver.quit()
            except:
                pass
            driver = start_driver()
            continue

        except Exception as e:
            print("Error:", link)
            print(e)
            continue


try:
    driver.quit()
except Exception:
    pass

print("\nDone")
if os.path.exists(OUTPUT_FILE):
    print("Rows collected:", len(pd.read_csv(OUTPUT_FILE)))
print("Saved:", OUTPUT_FILE)