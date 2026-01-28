import requests
from bs4 import BeautifulSoup
import pandas as pd
import time
from datetime import datetime
import random

# --- CONFIGURATION FROM RESEARCH PROPOSAL ---

# Subreddits identified in Methodology [1]
# Subreddits identified in Methodology [1]
SUBREDDITS = ["UniUK", "GradSchool", "AskAcademia", "Students", "csMajors", "ChatGPT", "college"]


# Keywords for RQ1 (Usage) and RQ2 (False Positives/Risk) [1, 2]
KEYWORDS = [
    "ChatGPT", "GPT", "LLM", "AI", "AI writing",
    "assignment", "exam", "essay", "homework",
    "plagiarism", "cheating", "academic integrity",
    "Turnitin", "GPTZero", "AI detector",
    "panic", "stress", "anxious", "worried",
    "deadline", "burnout", "policy", "appeal",
    "coding help",]

TARGET_YEAR = 2022
OUTPUT_FILENAME = "reddit_data_2022_bs4.csv"

# Headers are required to mimic a real browser, otherwise Reddit blocks the request
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/130.0.0.0 Safari/537.36",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,image/avif,image/webp,image/apng,/;q=0.8",
    "Accept-Language": "en-US,en;q=0.9",
    "Referer": "https://www.reddit.com/",
    "Connection": "keep-alive",
    "Upgrade-Insecure-Requests": "1"
}

def parse_time(timestr):
    """
    Parses the datetime string from old.reddit HTML.
    Format usually looks like: 2023-06-07T14:30:00+00:00
    """
    try:
        # Parse ISO format string to datetime object
        dt_obj = datetime.fromisoformat(timestr)
        return dt_obj.year, dt_obj.isoformat()
    except Exception:
        return None, None
    
def get_post_details(post_url, headers):
    try:
        time.sleep(1) # Polite delay
        response = requests.get(post_url, headers=headers, timeout=10)
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Get Body Text (For RQ1)
        body_text = ""
        entry_div = soup.find('div', class_='entry unvoted')
        if entry_div:
            usertext = entry_div.find('div', class_='usertext-body')
            if usertext:
                body_text = usertext.get_text(separator=' ', strip=True)

        # Get Comments (For RQ2)
        comments_text = []
        comment_area = soup.find('div', class_='commentarea')
        if comment_area:
            entries = comment_area.find_all('div', class_='entry', limit=10)
            for entry in entries:
                c_body = entry.find('div', class_='usertext-body')
                if c_body:
                    comments_text.append(c_body.get_text(separator=' ', strip=True))
        
        return body_text, " | ".join(comments_text)
    except:
        return "", ""

def scrape_old_reddit(subreddit, query, target_year):
    collected_data = []
    # URL structure for Old Reddit Search, sorted by NEW to handle dates chronologically
    base_url = f"https://old.reddit.com/r/{subreddit}/search?q={query}&restrict_sr=on&sort=new&t=all"
    
    next_page = base_url
    
    print(f"   Searching r/{subreddit} for '{query}'...")

    # Limit pages to prevent infinite loops (adjust as necessary)
    max_pages = 20 
    page_count = 0

    while next_page and page_count < max_pages:
        try:
            # Add random delay to appear more human-like
            time.sleep(random.uniform(2, 5))
            
            response = requests.get(next_page, headers=HEADERS, timeout=10)
            if response.status_code != 200:
                print(f"      HTTP {response.status_code} - Reddit may be blocking requests")
                # Increase wait time if blocked
                if response.status_code == 429 or response.status_code == 403:
                    time.sleep(30)
                break
            
            soup = BeautifulSoup(response.text, 'html.parser')
            
            # Find all search result blocks
            search_results = soup.find_all('div', class_='search-result-link')
            
            if not search_results:
                print(f"      No results found on page {page_count}")
                break

            print(f"      Found {len(search_results)} posts on page {page_count}")

            for result in search_results:
                try:
                    # Title Extraction
                    title_tag = result.find('a', class_='search-title')
                    title = title_tag.text.strip() if title_tag else "No Title"
                    link = title_tag['href'] if title_tag else "No Link"
                    
                    # Date Extraction
                    # Old Reddit stores exact time in the <time> tag's datetime attribute
                    time_tag = result.find('time')
                    if time_tag and 'datetime' in time_tag.attrs:
                        raw_date = time_tag['datetime']
                        year, iso_date = parse_time(raw_date)
                        
                        # --- FILTER LOGIC FOR 2023 ---
                        if year == target_year:
                            # Adheres to ethical guidelines: No usernames stored [3]
                            full_body, full_comments = get_post_details(link, HEADERS) 
                            collected_data.append({
                                "subreddit": subreddit,
                                "link": link,
                                "title": title,
                                "body": full_body,
                                "comments": full_comments,
                                "year": year,
                                "date": iso_date,
                                "scraped_at": datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
                            })
                        elif year and year < target_year:
                            # If we hit 2023, we can stop searching this keyword (since we sort by new)
                            # Return primarily to stop the loop for this specific keyword
                            return collected_data
                            
                except Exception as e:
                    continue

            # Pagination: Find the "next" button link
            next_button = soup.find('span', class_='nextprev')
            if next_button:
                next_link_tag = next_button.find('a', rel='nofollow next')
                if next_link_tag:
                    next_page = next_link_tag['href']
                    page_count += 1
                    time.sleep(2) # Polite delay
                else:
                    next_page = None
            else:
                next_page = None

        except Exception as e:
            print(f"      Error on page {page_count}: {e}")
            break
            
    return collected_data

def main():
    all_results = []
    
    print(f"Starting BeautifulSoup Scraping for YEAR: {TARGET_YEAR}")
    print(f"Total searches to perform: {len(SUBREDDITS)} subreddits × {len(KEYWORDS)} keywords = {len(SUBREDDITS) * len(KEYWORDS)}")
    
    for sub in SUBREDDITS:
        print(f"\n=== Processing r/{sub} ===")
        for keyword in KEYWORDS:
            data = scrape_old_reddit(sub, keyword, TARGET_YEAR)
            if data:
                print(f"      ✓ Collected {len(data)} posts for '{keyword}'")
                all_results.extend(data)
            # Increase delay between keyword searches
            time.sleep(random.uniform(3, 7)) 

    # Save to CSV
    if all_results:
        df = pd.DataFrame(all_results)
        # Drop duplicates based on link to handle overlapping keywords
        df.drop_duplicates(subset=['link'], inplace=True)
        
        df.to_csv(OUTPUT_FILENAME, index=False)
        print(f"\n✓ Collection Complete. Saved {len(df)} records to {OUTPUT_FILENAME}")
    else:
        print("\n✗ No data found for 2022.")
        print("   This could be due to:")
        print("   1. Reddit blocking the requests (HTTP 403/429)")
        print("   2. No posts matching the keywords in 2022")
        print("   3. Old Reddit search not returning results")
        print("\n   Try:")
        print("   - Increasing delays between requests")
        print("   - Using fewer, more specific keywords")
        print("   - Checking if old.reddit.com is still accessible")

if __name__ == "__main__":
    main()