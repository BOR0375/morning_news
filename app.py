from flask import Flask, render_template_string
import feedparser
from openai import OpenAI
import os

# ---------------------------
# OpenAI API (Render 환경변수 사용)
# ---------------------------
client = OpenAI(api_key=os.environ.get("OPENAI_API_KEY"))

# ---------------------------
# RSS 주소
# ---------------------------
FEEDS = [
    ("https://www.mk.co.kr/rss/30100041/", False),
    ("https://www.hankyung.com/feed/economy", False),
    ("https://www.hankyung.com/feed/finance", False),
    ("https://feeds.content.dowjones.io/pu/rss/WSJcomUSBusiness.xml", True),
    ("http://feeds.bbci.co.uk/news/business/rss.xml", True)
]

# ---------------------------
# 번역
# ---------------------------
def translate_to_korean(text):
    try:
        prompt = f"다음 영어 뉴스 제목을 자연스럽게 한국어로 번역해줘:\n{text}"
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=60
        )
        return response.choices[0].message.content.strip()
    except:
        return text

# ---------------------------
# 요약
# ---------------------------
def summarize_news(title):
    try:
        prompt = f"""
        다음 뉴스 제목을 보고 핵심 내용을 2~3줄로 간단히 요약해줘.
        너무 길지 않게 정리해줘.

        제목: {title}
        """
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=150
        )
        return response.choices[0].message.content.strip()
    except:
        return "요약 실패"

# ---------------------------
# 뉴스 가져오기
# ---------------------------
def fetch_news(top_n=3):
    all_news = []
    seen_titles = set()

    for url, need_translate in FEEDS:
        feed = feedparser.parse(url)
        source = feed.feed.get("title", "뉴스")

        for entry in feed.entries[:top_n]:
            title = entry.title.strip()

            if title in seen_titles:
                continue
            seen_titles.add(title)

            if need_translate:
                title = translate_to_korean(title)

            summary = summarize_news(title)

            all_news.append({
                "source": source,
                "title": title,
                "summary": summary,
                "link": entry.link
            })

    return all_news

# ---------------------------
# Flask
# ---------------------------
app = Flask(__name__)

HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="ko">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>오늘의 경제 뉴스 요약</title>

<style>
:root { --bg:#ffffff; --text:#000000; --card:#f4f4f4; }
body.dark { --bg:#121212; --text:#ffffff; --card:#1e1e1e; }

body {
    margin:0; padding:20px;
    font-family:Arial,sans-serif;
    background:var(--bg); color:var(--text);
    transition:0.3s;
}

.container { max-width:900px; margin:auto; }

.news-item {
    background:var(--card);
    padding:15px;
    margin-bottom:20px;
    border-radius:10px;
}

.title {
    font-size:18px;
    font-weight:bold;
    text-decoration:none;
    color:#1a73e8;
}

.summary { margin-top:8px; }

button {
    padding:8px 15px;
    margin-right:10px;
    cursor:pointer;
    border-radius:5px;
    border:none;
}

.top-bar {
    display:flex;
    justify-content:space-between;
    align-items:center;
    margin-bottom:20px;
}
</style>

<script>
function toggleDarkMode() {
    document.body.classList.toggle("dark");
}
</script>

</head>
<body>

<div class="container">

<div class="top-bar">
    <h2>📈 오늘의 경제 뉴스 요약</h2>
    <div>
        <button onclick="location.reload()">🔄 새로고침</button>
        <button onclick="toggleDarkMode()">🌙 다크모드</button>
    </div>
</div>

{% for item in news %}
<div class="news-item">
    <div style="font-size:14px; color:gray;">
        [{{ item.source }}]
    </div>
    <a href="{{ item.link }}" target="_blank" class="title">
        {{ item.title }}
    </a>
    <div class="summary">
        {{ item.summary }}
    </div>
</div>
{% endfor %}

</div>
</body>
</html>
"""

@app.route("/")
def home():
    news = fetch_news()
    return render_template_string(HTML_TEMPLATE, news=news)

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))