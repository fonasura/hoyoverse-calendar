
import json
import urllib.request
from datetime import datetime, timedelta, date
from pathlib import Path

BASE_URL = "https://starrailassistant.top/api/v1/activity"

GAMES = {
    "ys": "原",
    "sr": "星铁",
    "zzz": "Z",
}

def fetch_events(game, prefix):
    url = f"{BASE_URL}/{game}.json"
    request = urllib.request.Request(
        url,
        headers={"User-Agent": "HoyoCalendar/1.0"}
    )

    with urllib.request.urlopen(request, timeout=30) as response:
        data = json.loads(response.read().decode("utf-8"))

    events = []

    for item in data.get("activities", []):
        name = item.get("name", "").strip()
        end_time = item.get("endTime")

        if not name or not end_time:
            continue

        try:
            end_date = datetime.fromisoformat(
                end_time.replace("Z", "+00:00")
            ).date()
        except (ValueError, TypeError):
            continue

        # 活动结束日期提前一天，作为全天截止日
        deadline = end_date - timedelta(days=1)

        events.append({
            "name": f'{prefix}「{name}」',
            "date": deadline,
            "description": item.get("description", ""),
        })

    return events


def escape_ics(value):
    return (
        str(value)
        .replace("\\", "\\\\")
        .replace(";", "\\;")
        .replace(",", "\\,")
        .replace("\n", "\\n")
    )


def create_calendar(events):
    now = datetime.utcnow().strftime("%Y%m%dT%H%M%SZ")

    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//HoyoVerse//Game Deadline Calendar//CN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:米哈游限时活动截止日历",
        "X-WR-TIMEZONE:Asia/Tokyo",
    ]

    for event in events:
        day = event["date"]
        next_day = day + timedelta(days=1)

        uid = (
            f'{day.strftime("%Y%m%d")}-'
            f'{escape_ics(event["name"])}@hoyoverse-calendar'
        )

        lines.extend([
            "BEGIN:VEVENT",
            f"UID:{uid}",
            f"DTSTAMP:{now}",
            f"DTSTART;VALUE=DATE:{day.strftime('%Y%m%d')}",
            f"DTEND;VALUE=DATE:{next_day.strftime('%Y%m%d')}",
            f"SUMMARY:{escape_ics(event['name'])}",
            f"DESCRIPTION:{escape_ics(event['description'])}",
            "END:VEVENT",
        ])

    lines.append("END:VCALENDAR")

    Path("calendar.ics").write_text(
        "\r\n".join(lines) + "\r\n",
        encoding="utf-8"
    )


def main():
    all_events = []

    for game, prefix in GAMES.items():
        try:
            events = fetch_events(game, prefix)
            all_events.extend(events)
            print(f"{prefix}: 获取到 {len(events)} 个活动")
        except Exception as error:
            print(f"{prefix}: 获取失败：{error}")

    # 按截止日期排序
    all_events.sort(key=lambda event: event["date"])

    create_calendar(all_events)

    print(f"日历生成完成，共 {len(all_events)} 个活动")


if __name__ == "__main__":
    main()
