"""The CSV is the curriculum; titles are labels, never identities."""
import csv
import io
import re
from graphlib import CycleError, TopologicalSorter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
FIELDS = ["ID", "Tier", "Data context", "Chapter", "Tags", "Prerequisites", "Time (h)", "Topics"]
TIERS = ["T1 Essentials", "T2 Developer", "T3 Expert"]


def parse_csv(data):
    reader = csv.DictReader(io.StringIO(data.decode("utf-8-sig"), newline=""))
    if reader.fieldnames != FIELDS:
        raise ValueError(f"Expected CSV columns {FIELDS}")
    chapters = []
    for row in reader:
        if None in row or None in row.values():
            raise ValueError("Malformed CSV row")
        if any(not row[key].strip() for key in FIELDS if key != "Prerequisites"):
            raise ValueError(f"Missing curriculum field in chapter {row['ID']}")
        number = int(row["ID"])
        if number < 1 or row["Tier"] not in TIERS:
            raise ValueError(f"Invalid chapter ID or tier: {row['ID']}")
        identifier = f"ch{number:02}"
        topics = []
        for index, raw in enumerate(re.split(r"\s+\|\s+", row["Topics"]), 1):
            if not raw.strip():
                raise ValueError(f"Empty topic in {identifier}")
            topics.append({"id": f"{identifier}-t{index:02}", "raw": raw})
        if not 0 < float(row["Time (h)"]) < float("inf"):
            raise ValueError(f"Invalid duration for {identifier}")
        chapters.append({
            "id": identifier, "number": number, "tier": row["Tier"],
            "context": row["Data context"], "title": row["Chapter"],
            "tags": [tag.strip() for tag in row["Tags"].split(",") if tag.strip()],
            "prerequisites": [f"ch{int(value.strip()):02}" for value in row["Prerequisites"].split(",") if value.strip()],
            "hours": row["Time (h)"], "topics": topics,
        })
    graph = {chapter["id"]: chapter["prerequisites"] for chapter in chapters}
    if len(graph) != len(chapters):
        raise ValueError("Duplicate chapter IDs")
    unknown = [key for keys in graph.values() for key in keys if key not in graph]
    if unknown:
        raise ValueError(f"Unknown prerequisite {unknown[0]}")
    try:
        TopologicalSorter(graph).prepare()
    except CycleError as error:
        raise ValueError(f"Prerequisite cycle at {error.args[1][0]}") from None
    return chapters


def load_curriculum():
    return parse_csv((ROOT / "course" / "authoring" / "curriculum.csv").read_bytes())
