from flask import Flask, request, jsonify, Response
import yt_dlp

app = Flask(__name__)

HTML_PAGE = """<!DOCTYPE html>
<html lang="my">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>KYAWZIN SEARCH • Instant Media Search</title>
  <style>
    :root {
      --bg: #070b0a;
      --panel: #0e1613;
      --card: #14211b;
      --card-hover: #1a2b23;
      --accent: #00d26a;
      --accent-soft: rgba(0, 210, 106, 0.14);
      --text: #f3f8f5;
      --muted: #93a79e;
      --border: rgba(255, 255, 255, 0.08);
    }
    * { box-sizing: border-box; margin: 0; padding: 0; font-family: "Segoe UI", system-ui, sans-serif; }
    body {
      background: radial-gradient(circle at top, #10261d 0%, var(--bg) 55%);
      color: var(--text);
      min-height: 100vh;
      padding: 16px;
      display: flex;
      justify-content: center;
    }
    .wrap { width: 100%; max-width: 760px; }
    .head { display: flex; align-items: center; gap: 12px; margin-bottom: 16px; }
    .badge {
      width: 44px; height: 44px; border-radius: 13px;
      background: linear-gradient(135deg, var(--accent), #008a47);
      color: #041109; font-weight: 800; display: grid; place-items: center; font-size: 18px;
    }
    .head h1 { font-size: 18px; }
    .head p { font-size: 12px; color: var(--muted); }

    .search-row { display: flex; gap: 8px; margin-bottom: 16px; }
    .search-row input {
      flex: 1; background: var(--panel); border: 1px solid var(--border);
      color: var(--text); padding: 13px 14px; border-radius: 13px; font-size: 15px; outline: none;
    }
    .search-row input:focus { border-color: var(--accent); }
    .search-row button {
      background: var(--accent); color: #041109; border: none;
      padding: 0 18px; border-radius: 13px; font-weight: 800; font-size: 14px; cursor: pointer;
    }

    .player-box {
      display: none; background: var(--panel); border: 1px solid rgba(0, 210, 106, 0.35);
      border-radius: 18px; overflow: hidden; margin-bottom: 16px;
    }
    .player-box.show { display: block; }
    .player-top {
      padding: 10px 14px; display: flex; justify-content: space-between; align-items: center; gap: 10px;
      font-size: 13px; font-weight: 700;
    }
    .close-btn {
      background: var(--card); color: var(--text); border: 1px solid var(--border);
      padding: 6px 10px; border-radius: 8px; cursor: pointer; font-size: 12px;
    }
    .frame-wrap { position: relative; width: 100%; padding-top: 56.25%; background: #000; }
    .frame-wrap iframe { position: absolute; inset: 0; width: 100%; height: 100%; border: 0; }

    .results { display: grid; gap: 10px; }
    .item {
      background: var(--card); border: 1px solid var(--border); border-radius: 15px;
      padding: 10px; display: flex; gap: 12px; align-items: center; cursor: pointer; transition: 0.15s;
    }
    .item:hover { background: var(--card-hover); border-color: rgba(0, 210, 106, 0.4); }
    .thumb { width: 108px; height: 64px; object-fit: cover; border-radius: 10px; background: #000; flex-shrink: 0; }
    .meta { min-width: 0; flex: 1; }
    .title { font-size: 14px; font-weight: 700; line-height: 1.35; display: -webkit-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; }
    .sub { font-size: 12px; color: var(--muted); margin-top: 4px; }
    .status { text-align: center; color: var(--muted); padding: 24px 0; font-size: 14px; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="head">
      <div class="badge">▶</div>
      <div>
        <h1>KYAWZIN SEARCH</h1>
        <p>နာမည်ရိုက်ရှာပြီး ချက်ချင်းဖွင့်နားထောင်ရန်</p>
      </div>
    </div>

    <div class="player-box" id="playerBox">
      <div class="player-top">
        <span id="nowPlaying">Playing...</span>
        <button class="close-btn" id="closeBtn">✕ ပိတ်မည်</button>
      </div>
      <div class="frame-wrap">
        <iframe id="ytFrame" src="" allow="autoplay; encrypted-media; picture-in-picture" allowfullscreen></iframe>
      </div>
    </div>

    <form class="search-row" id="searchForm">
      <input type="text" id="qInput" placeholder="သီချင်း / ဇာတ်လမ်း / Audiobook နာမည် ရိုက်ထည့်ပါ..." required />
      <button type="submit">ရှာမည်</button>
    </form>

    <div class="results" id="results">
      <div class="status">အပေါ်က Box ထဲမှာ နာမည်ရိုက်ပြီး "ရှာမည်" ကို နှိပ်ပါ။</div>
    </div>
  </div>

  <script>
    const form = document.getElementById("searchForm");
    const qInput = document.getElementById("qInput");
    const resultsEl = document.getElementById("results");
    const playerBox = document.getElementById("playerBox");
    const ytFrame = document.getElementById("ytFrame");
    const nowPlaying = document.getElementById("nowPlaying");

    function fmtDur(sec) {
      if (!sec) return "";
      const m = Math.floor(sec / 60);
      const s = Math.floor(sec % 60);
      return `${m}:${String(s).padStart(2, "0")}`;
    }

    function playVideo(id, title) {
      ytFrame.src = `https://www.youtube.com/embed/${id}?autoplay=1&rel=0`;
      nowPlaying.textContent = title;
      playerBox.classList.add("show");
      window.scrollTo({ top: 0, behavior: "smooth" });
    }

    document.getElementById("closeBtn").onclick = () => {
      ytFrame.src = "";
      playerBox.classList.remove("show");
    };

    form.onsubmit = async (e) => {
      e.preventDefault();
      const q = qInput.value.trim();
      if (!q) return;
      resultsEl.innerHTML = `<div class="status">ရှာဖွေနေပါသည်...</div>`;
      try {
        const res = await fetch(`/api/search?q=${encodeURIComponent(q)}`);
        const data = await res.json();
        if (!data.items || !data.items.length) {
          resultsEl.innerHTML = `<div class="status">ရလဒ် မတွေ့ပါ။ တခြားနာမည်နဲ့ ထပ်ရှာကြည့်ပါ။</div>`;
          return;
        }
        resultsEl.innerHTML = data.items.map(v => `
          <div class="item" onclick="playVideo('${v.id}', ${JSON.stringify(v.title)})">
            <img class="thumb" src="${v.thumbnail || ""}" alt="" />
            <div class="meta">
              <div class="title">${v.title}</div>
              <div class="sub">${v.channel || ""} ${v.duration ? "• " + fmtDur(v.duration) : ""}</div>
            </div>
          </div>
        `).join("");
      } catch (err) {
        resultsEl.innerHTML = `<div class="status">ရှာဖွေရာတွင် အမှားဖြစ်သွားပါသည်။</div>`;
      }
    };
  </script>
</body>
</html>
"""

@app.route("/")
def index():
    return Response(HTML_PAGE, mimetype="text/html")

@app.route("/api/search")
def api_search():
    q = (request.args.get("q") or "").strip()
    if not q:
        return jsonify({"items": []})

    ydl_opts = {
        "quiet": True,
        "no_warnings": True,
        "extract_flat": True,
        "skip_download": True,
    }
    items = []
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(f"ytsearch10:{q}", download=False)
            for entry in (info.get("entries") or []):
                vid = entry.get("id")
                if not vid:
                    continue
                thumbs = entry.get("thumbnails") or []
                thumb_url = entry.get("thumbnail") or (thumbs[-1].get("url") if thumbs else "")
                items.append({
                    "id": vid,
                    "title": entry.get("title") or "Untitled",
                    "channel": entry.get("uploader") or entry.get("channel") or "",
                    "duration": entry.get("duration"),
                    "thumbnail": thumb_url,
                })
    except Exception as e:
        return jsonify({"items": [], "error": str(e)}), 500

    return jsonify({"items": items})

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
