from flask import Flask, render_template, request, redirect, send_file
import re
import yt_dlp
from openpyxl import Workbook
import io
from difflib import SequenceMatcher

app = Flask(__name__)

database = []
current_results = []

def ambil_username(link):
    match = re.search(r"@([\w\.]+)", link)
    return match.group(1) if match else "Tidak ditemukan"

def ambil_caption(link):
    try:
        ydl_opts = {'quiet': True, 'skip_download': True}
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(link, download=False)
            return info.get("description", "")
    except:
        return "Gagal ambil caption"

def mirip(a, b):
    return SequenceMatcher(None, a, b).ratio() > 0.7

def cek_caption(caption, rules):
    words = caption.lower().split()
    for rule in rules:
        for word in words:
            if mirip(rule.lower(), word):
                return True
    return False

def cek_link(link):
    return re.search(r"(tiktok\.com|instagram\.com)", link.lower())

def validasi(caption, link, rules):
    if cek_caption(caption, rules) and cek_link(link):
        return "TRUE"
    return "FALSE"

def ambil_video_dari_profile(link_profile):
    hasil = []
    ydl_opts = {'quiet': True, 'extract_flat': True, 'skip_download': True}

    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(link_profile, download=False)

            if "entries" in info:
                for video in info["entries"][:5]:
                    try:
                        detail = ydl.extract_info(video["url"], download=False)
                        hasil.append({
                            "link": video["url"],
                            "caption": detail.get("description", "")
                        })
                    except:
                        continue
    except:
        pass

    return hasil

@app.route("/", methods=["GET", "POST"])
def index():
    global current_results

    if request.method == "POST":
        link = request.form["link"]
        rules_input = request.form.get("rules")

        current_results = []

        rules = [r.strip() for r in rules_input.split(",")] if rules_input else ["#ads","#endorse"]

        if "video" in link:
            username = ambil_username(link)
            caption = ambil_caption(link)
            hasil = validasi(caption, link, rules)

            data = {"username": username, "caption": caption, "link": link, "hasil": hasil}
            current_results.append(data)
            database.append(data)

        else:
            videos = ambil_video_dari_profile(link)

            for vid in videos:
                hasil = validasi(vid["caption"], vid["link"], rules)

                data = {
                    "username": ambil_username(vid["link"]),
                    "caption": vid["caption"],
                    "link": vid["link"],
                    "hasil": hasil
                }

                current_results.append(data)
                database.append(data)

        return redirect("/dashboard")

    return render_template("index.html")

@app.route("/dashboard")
def dashboard():
    return render_template("dashboard.html", data=current_results)

@app.route("/export")
def export_excel():
    wb = Workbook()
    ws = wb.active
    ws.append(["Username","Caption","Link","Status"])

    for item in database:
        if item["hasil"] == "TRUE":
            ws.append([item["username"], item["caption"], item["link"], item["hasil"]])

    stream = io.BytesIO()
    wb.save(stream)
    stream.seek(0)

    return send_file(stream, as_attachment=True, download_name="valid.xlsx")
    
if __name__ == "__main__":
    app.run(debug=True)