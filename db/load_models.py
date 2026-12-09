"""Download AI models and their prices from OpenRouter and save them to db/data/models.csv."""
import csv
import requests

URL = "https://openrouter.ai/api/v1/models"
OUT_FILE = "db/data/models.csv"


def download_models():
    """Ask the OpenRouter API for its list of models."""
    response = requests.get(URL, timeout=30)
    response.raise_for_status()
    return response.json()["data"]


def to_rows(models):
    """Keep 5 fields per model and turn the prices into dollars per million tokens."""
    rows = []
    for m in models:
        if m["architecture"]["output_modalities"] != ["text"]:
            continue  # skip models that make images, audio, etc.; we only want text models
        input_price = float(m["pricing"]["prompt"])
        output_price = float(m["pricing"]["completion"])
        if input_price < 0 or output_price < 0:
            continue  # a few models have price -1 (variable price); we skip them
        rows.append({
            "model_id": m["id"],
            "name": m["name"],
            "context_length": m["context_length"],
            "input_price_per_m": input_price * 1_000_000,
            "output_price_per_m": output_price * 1_000_000,
        })
    return rows


def save_rows(rows):
    """Write the rows to a CSV file."""
    with open(OUT_FILE, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=rows[0].keys())
        writer.writeheader()
        writer.writerows(rows)


models = download_models()
rows = to_rows(models)
save_rows(rows)
print(f"Downloaded {len(models)} models, saved {len(rows)} rows to {OUT_FILE}")