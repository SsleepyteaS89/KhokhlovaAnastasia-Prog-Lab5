import csv
import heapq
import os
import time
import argparse

TEMP_FOLDER = "temp_py"

def get_key_index(field_name):
    headers = [
        "film_id", "title", "studio", "genre",
        "release_year", "cost", "revenue", "critic_score", "audience_score"
    ]
    return headers.index(field_name)

def convert_value(value):
    try:
        return float(value)
    except ValueError:
        return value

def estimate_row_bytes(row):
    return sum(len(str(x)) for x in row) + 64

def split_file(input_file, sort_key, chunk_mb=80):
    if not os.path.exists(TEMP_FOLDER):
        os.mkdir(TEMP_FOLDER)

    temp_files = []
    start = time.time()
    chunk_limit = chunk_mb * 1024 * 1024

    with open(input_file, "r", encoding="utf-8", newline="") as f:
        reader = csv.reader(f)
        headers = next(reader)
        key_index = get_key_index(sort_key)

        chunk = []
        used = 0
        part = 0

        for row in reader:
            if len(row) != len(headers):
                continue
            chunk.append(row)
            used += estimate_row_bytes(row)

            if used >= chunk_limit:
                chunk.sort(key=lambda x: convert_value(x[key_index]))
                temp_name = f"{TEMP_FOLDER}/temp_{part}.csv"
                with open(temp_name, "w", newline="", encoding="utf-8") as tf:
                    writer = csv.writer(tf)
                    writer.writerow(headers)
                    writer.writerows(chunk)
                temp_files.append(temp_name)
                chunk.clear()
                used = 0
                part += 1

        if chunk:
            chunk.sort(key=lambda x: convert_value(x[key_index]))
            temp_name = f"{TEMP_FOLDER}/temp_{part}.csv"
            with open(temp_name, "w", newline="", encoding="utf-8") as tf:
                writer = csv.writer(tf)
                writer.writerow(headers)
                writer.writerows(chunk)
            temp_files.append(temp_name)

    return temp_files, headers, time.time() - start

def merge_files(temp_files, output_file, sort_key, headers):
    start = time.time()
    key_index = get_key_index(sort_key)

    files = []
    heap = []
    counter = 0

    for i, fname in enumerate(temp_files):
        f = open(fname, "r", encoding="utf-8", newline="")
        reader = csv.reader(f)
        next(reader)
        row = next(reader, None)
        if row and len(row) == len(headers):
            heapq.heappush(heap, (convert_value(row[key_index]), counter, i, row))
            counter += 1
        files.append((f, reader))

    with open(output_file, "w", newline="", encoding="utf-8") as out:
        writer = csv.writer(out)
        writer.writerow(headers)
        while heap:
            key_val, _, idx, row = heapq.heappop(heap)
            writer.writerow(row)
            f, reader = files[idx]
            next_row = next(reader, None)
            if next_row and len(next_row) == len(headers):
                heapq.heappush(heap, (convert_value(next_row[key_index]), counter, idx, next_row))
                counter += 1

    for f, _ in files:
        f.close()

    return time.time() - start

def cleanup(temp_files):
    for f in temp_files:
        try:
            os.remove(f)
        except OSError:
            pass
    try:
        os.rmdir(TEMP_FOLDER)
    except OSError:
        pass

def external_sort(input_file, output_file, sort_key, chunk_mb=80):
    total_start = time.time()
    temp_files, headers, split_time = split_file(input_file, sort_key, chunk_mb)
    merge_time = merge_files(temp_files, output_file, sort_key, headers)
    cleanup(temp_files)
    total_time = time.time() - total_start
    return {"split": split_time, "merge": merge_time, "total": total_time}

if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--in", dest="input_file", default="films.csv")
    parser.add_argument("--out", dest="output_file", default="sorted_py.txt")
    parser.add_argument("--key", required=True)
    parser.add_argument("--chunk-mb", type=int, default=80)
    args = parser.parse_args()
    stats = external_sort(args.input_file, args.output_file, args.key, args.chunk_mb)
    print(f"split: {stats['split']:.2f}s merge: {stats['merge']:.2f}s total: {stats['total']:.2f}s")