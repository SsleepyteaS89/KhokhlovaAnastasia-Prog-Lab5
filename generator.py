import csv
import random
import os
import argparse

HEADERS = [
    "film_id", "title", "studio", "genre",
    "release_year", "cost", "revenue", "critic_score", "audience_score"
]

STUDIOS = ["Warner Bros", "Universal", "Paramount", "Sony", "Disney", "Netflix", "Apple TV+", "Amazon MGM"]
GENRES = ["Action", "Comedy", "Drama", "Horror", "Sci-Fi", "Romance", "Thriller", "Documentary"]
WORDS1 = ["Dark", "Lost", "Eternal", "Silent", "Last", "First", "Secret", "Final"]
WORDS2 = ["Horizon", "Journey", "Empire", "Kingdom", "Dream", "Shadow", "Legend", "Storm"]

def make_title():
    return f"{random.choice(WORDS1)} {random.choice(WORDS2)}: {random.randint(1000, 9999)}"

def generate_csv(filename="films.csv", target_gb=1.1, seed=42):
    random.seed(seed)
    target_bytes = int(target_gb * 1024 * 1024 * 1024)
    os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)
    with open(filename, "w", newline="", encoding="utf-8", buffering=1024*1024) as f:
        writer = csv.writer(f)
        writer.writerow(HEADERS)
        film_id = 0
        while os.path.getsize(filename) < target_bytes or film_id == 0:
            writer.writerow([
                film_id,
                make_title(),
                random.choice(STUDIOS),
                random.choice(GENRES),
                random.randint(1900, 2026),           # release_year
                round(random.uniform(10_000_000, 250_000_000), 2),   # cost
                round(random.uniform(50_000_000, 2_000_000_000), 2), # revenue
                round(random.uniform(1, 10), 1),      # critic_score
                round(random.uniform(1, 10), 1)       # audience_score
            ])
            film_id += 1
    print(f"CSV создан: {filename}, размер: {os.path.getsize(filename) / (1024**3):.2f} ГБ")

def generate_bin(filename="films.bin", target_gb=1.1, seed=42):
    random.seed(seed)
    target_bytes = int(target_gb * 1024 * 1024 * 1024)
    os.makedirs(os.path.dirname(filename) or ".", exist_ok=True)
    with open(filename, "w", encoding="utf-8", buffering=1024*1024) as f:
        f.write(",".join(HEADERS) + "\n")
        film_id = 0
        while os.path.getsize(filename) < target_bytes or film_id == 0:
            row = [
                film_id,
                make_title(),
                random.choice(STUDIOS),
                random.choice(GENRES),
                random.randint(1900, 2026),
                round(random.uniform(10_000_000, 250_000_000), 2),
                round(random.uniform(50_000_000, 2_000_000_000), 2),
                round(random.uniform(1, 10), 1),
                round(random.uniform(1, 10), 1)
            ]
            f.write(",".join(map(str, row)) + "\n")
            film_id += 1
    print(f"BIN создан: {filename}, размер: {os.path.getsize(filename) / (1024**3):.2f} ГБ")

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--format", choices=["csv", "bin", "both"], default="csv")
    parser.add_argument("--out-csv", default="films.csv")
    parser.add_argument("--out-bin", default="films.bin")
    parser.add_argument("--size-gb", type=float, default=1.1)
    args = parser.parse_args()
    if args.format in ("csv", "both"):
        generate_csv(args.out_csv, args.size_gb)
    if args.format in ("bin", "both"):
        generate_bin(args.out_bin, args.size_gb)