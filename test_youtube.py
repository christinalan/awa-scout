
import os
import requests
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("YOUTUBE_API_KEY")

if not api_key:
    raise ValueError("YOUTUBE_API_KEY is missing from .env")

url = "https://www.googleapis.com/youtube/v3/search"

params = {
    "part": "snippet",
    "q": "indie TTRPG zines",
    "type": "video",
    "maxResults": 5,
    "key": api_key,
}

response = requests.get(url, params=params, timeout=20)
response.raise_for_status()

data = response.json()

for item in data.get("items", []):
    video_id = item["id"]["videoId"]
    title = item["snippet"]["title"]

    print(title)
    print(f"https://www.youtube.com/watch?v={video_id}")
    print()
