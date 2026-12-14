from datetime import datetime, timezone
import json
from pathlib import Path
import requests

FORBES_URL = (
    "https://www.forbes.com/forbesapi/person/billionaires/0/position/true.json"
)
HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    ),
    "Accept": "application/json",
    "Referer": "https://www.forbes.com/real-time-billionaires/",
}


def classify_mechanism(person: dict) -> tuple[str, str]:
  self_made = person.get("selfMade")
  industries = person.get("industries") or []
  industry = industries[0] if industries else "Diversified"
  source = (person.get("source") or "").lower()

  origin = "Self-Made" if self_made is True else "Inherited"
  if self_made is None:
    rank = person.get("selfMadeRank")
    origin = "Self-Made" if (rank and int(rank) >= 6) else "Inherited"

  if origin == "Inherited":
    return origin, "Multi-Generational Equity & Family Holding"
  if "Technology" in industry:
    return origin, "Founder Equity & Scalable Platform / AI Compounding"
  if "Finance" in industry:
    return origin, "Carried Interest, Quant Alpha & Asset Management"
  if any(k in source for k in ("crypto", "binance", "tether", "coinbase")):
    return origin, "Digital Asset Infrastructure & Exchange Fees"
  if "Real Estate" in industry:
    return origin, "Leveraged Property Development & Asset Appreciation"
  return origin, "Operating Margin & Global Distribution Scale"


def main():
  resp = requests.get(FORBES_URL, headers=HEADERS, timeout=45)
  resp.raise_for_status()
  raw_list = resp.json().get("personList", {}).get("personsLists", [])

  cleaned = []
  for idx, p in enumerate(raw_list, start=1):
    worth_millions = p.get("finalWorth") or p.get("estWorthPrev")
    if not worth_millions or worth_millions < 1000:
      continue

    industries = p.get("industries") or []
    industry = industries[0] if industries else "Diversified"
    origin, mechanism = classify_mechanism(p)

    cleaned.append({
        "rank": p.get("rank") or idx,
        "name": p.get("personName") or "Unknown",
        "netWorthB": round(float(worth_millions) / 1000.0, 2),
        "country": p.get("countryOfCitizenship") or "Unknown",
        "state": p.get("state") or "",
        "city": p.get("city") or "",
        "industry": industry,
        "source": p.get("source") or industry,
        "origin": origin,
        "mechanism": mechanism,
        "age": p.get("age"),
        "gender": p.get("gender") or "",
        "bio": " ".join(p.get("bios") or [])[:450],
    })

  cleaned.sort(key=lambda x: (-x["netWorthB"], x["rank"]))
  for i, row in enumerate(cleaned, start=1):
    row["rank"] = i

  out_dir = Path("data")
  out_dir.mkdir(parents=True, exist_ok=True)
  payload = {
      "updatedAt": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
      "count": len(cleaned),
      "records": cleaned,
  }
  (out_dir / "billionaires.json").write_text(
      json.dumps(payload, ensure_ascii=False), encoding="utf-8"
  )
  print(f"Wrote {len(cleaned)} billionaires to data/billionaires.json")


if __name__ == "__main__":
  main()
