import requests, time

url = "https://api.pushshift.io/reddit/search/submission/?subreddit=AskAcademia&q=*&size=5"

for i in range(5):
    r = requests.get(url).json()
    print(f"Attempt {i+1}: {len(r.get('data', []))} posts")
    time.sleep(600)
