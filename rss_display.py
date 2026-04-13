import re
from typing import Any

import feedparser
import tomllib
import requests
from feedparser import FeedParserDict

CLEAR_STYLE = "\033[0m"

with open("./config.toml", "rb") as file:
    config: dict[str, Any] = tomllib.load(file)["display"][0]

config = {k: v.encode().decode("unicode_escape") if isinstance(v, str) else v for k, v in config.items()}

feed: FeedParserDict = feedparser.parse(requests.get(config["rss_url"]).content)

with open(config["ascii_file"], "r") as file:
    print(config["ascii_style"])
    print(file.read())
    print(CLEAR_STYLE)

print(config["start_phrase"] + "\n")

for i in sorted(feed.entries,key=lambda a: not re.sub(r"<.*?>", "",  a.description + "\n").strip())[:config["article_amount"]]:
    print(f"{config["title_color"]}{i.title}{CLEAR_STYLE}")
    print(f"{config["detail_color"]}{str(i.authors[0]["name"])},{CLEAR_STYLE}", end=" ")
    print(f"{config["detail_color"]}{str(i.published).split('T')[0]}{CLEAR_STYLE}")
    print(re.sub(r"<.*?>", "",  i.description + "\n"))

print("\n" + config["end_phrase"])