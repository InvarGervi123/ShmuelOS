#!/usr/bin/env python3
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys
from zipfile import ZipFile

MAPPING = """power-connected|חיבור מטען|Charger connected
battery-critical|סוללה קריטית|Battery critical
battery-low|סוללה חלשה|Battery low
network-offline|ניתוק מהאינטרנט|Network disconnected
network-online|חיבור לאינטרנט|Network connected
usb-removed|ניתוק USB|USB removed
usb-added|חיבור USB|USB connected
success|פעולה שהסתיימה בהצלחה|Action successful
notification|התראה רגילה|Notification
warning|הודעת אזהרה|Warning
resume|התעוררות ממצב שינה|Wake from sleep
sleep|כניסה למצב שינה|Enter sleep
unlock|ביטול נעילת מסך|Screen unlocked
lock|נעילת מסך|Screen locked
logout|יציאה ממשתמש|Sign out
login|כניסה למשתמש|Sign in
reboot|הפעלה מחדש|Restart
shutdown|כיבוי מחשב|Shut down
startup|הפעלת מחשב|Computer startup
os-install-complete|סיום התקנת SHMUELOS|ShmuelOS installation complete
app-crash|קריסת תוכנה|Application crash
install-complete|סיום התקנת תוכנה|Application installation complete
download-complete|סיום הורדת קובץ|Download complete
trash-empty|ריקון סל מחזור|Trash emptied
power-disconnected|ניתוק מטען|Charger disconnected"""


def main():
    source, ffmpeg = sys.argv[1:]
    dest = Path(__file__).resolve().parents[1] / "config/includes.chroot/usr/share/shmuelos/yam/sounds"
    mapping = {he: (event, label) for event, he, label in
               (line.split("|") for line in MAPPING.splitlines())}
    records = {}
    with ZipFile(source, metadata_encoding="utf-8") as archive:
        entries = [item for item in archive.infolist() if not item.is_dir()]
        if len(entries) != len(mapping) or {Path(e.filename).stem for e in entries} != mapping.keys():
            raise ValueError("Unexpected sound archive contents")
        for entry in entries:
            event, label = mapping[Path(entry.filename).stem]
            original = archive.read(entry)
            base = [ffmpeg, "-hide_banner", "-nostdin", "-i", "pipe:0", "-vn", "-ac", "1"]
            stats = subprocess.run(base + ["-af", "volumedetect", "-f", "null", "-"],
                                   input=original, capture_output=True, check=True).stderr.decode()
            mean, peak = (float(re.search(rf"{key}_volume: (-?[\d.]+) dB", stats)[1])
                          for key in ("mean", "max"))
            gain = min(-20 - mean, -3 - peak)
            subprocess.run(base + ["-loglevel", "error", "-af", f"volume={gain:.2f}dB",
                                   "-ar", "44100", "-map_metadata", "-1", "-c:a", "libvorbis",
                                   "-q:a", "4", "-y", str(dest / f"{event}.ogg")],
                           input=original, check=True)
            records[event] = {"label": label, "original": entry.filename,
                              "source_sha256": hashlib.sha256(original).hexdigest(),
                              "gain_db": round(gain, 2)}
    (dest / "events.json").write_text(
        json.dumps(records, ensure_ascii=False, indent=2, sort_keys=True) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
