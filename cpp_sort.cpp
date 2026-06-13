#include <iostream>
#include <fstream>
#include <vector>
#include <queue>
#include <string>
#include <algorithm>
#include <chrono>
#include <cstdio>
#include <sstream>

using namespace std;
using namespace chrono;

int key_index = 1;
bool numeric_key = false;
size_t chunk_bytes = 80 * 1024 * 1024;
string temp_prefix = "temp_cpp_";

void trim_crlf(string& s) {
    while (!s.empty() && (s.back() == '\r' || s.back() == '\n'))
        s.pop_back();
}

vector<string> parse_csv_line(const string& line) {
    vector<string> fields;
    string field;
    bool in_quotes = false;
    for (size_t i = 0; i < line.size(); ++i) {
        char c = line[i];
        if (c == '"') {
            if (in_quotes && i + 1 < line.size() && line[i+1] == '"') {
                field += '"';
                ++i;
            } else {
                in_quotes = !in_quotes;
            }
        } else if (c == ',' && !in_quotes) {
            fields.push_back(field);
            field.clear();
        } else {
            field += c;
        }
    }
    fields.push_back(field);
    return fields;
}

string get_field(const string& line, int idx) {
    auto fields = parse_csv_line(line);
    if (idx < (int)fields.size()) return fields[idx];
    return "";
}

double to_double(const string& s) {
    char* end = nullptr;
    double val = strtod(s.c_str(), &end);
    return (end == s.c_str()) ? 0.0 : val;
}

size_t estimate_line_mem(const string& line) {
    return line.size() + 64;
}

struct Record {
    string line;
    double num_key;
    string str_key;
};

Record make_record(const string& line, int key_idx, bool numeric) {
    Record rec;
    rec.line = line;
    string key_str = get_field(line, key_idx);
    if (numeric) {
        rec.num_key = to_double(key_str);
    } else {
        rec.str_key = key_str;
    }
    return rec;
}

string temp_filename(int part) {
    return temp_prefix + to_string(part) + ".csv";
}

vector<string> split_into_runs(const string& input_file) {
    ifstream in(input_file);
    if (!in.is_open()) {
        cerr << "Ошибка: не удалось открыть " << input_file << endl;
        return {};
    }

    string header;
    getline(in, header);
    trim_crlf(header);

    vector<string> temp_files;
    vector<Record> buffer;
    buffer.reserve(200000);
    size_t used_mem = 0;
    int part = 0;
    string line;

    while (getline(in, line)) {
        trim_crlf(line);
        if (line.empty()) continue;

        Record rec = make_record(line, key_index, numeric_key);
        used_mem += estimate_line_mem(line);
        buffer.push_back(std::move(rec));

        if (used_mem >= chunk_bytes) {
            if (numeric_key) {
                sort(buffer.begin(), buffer.end(),
                     [](const Record& a, const Record& b) { return a.num_key < b.num_key; });
            } else {
                sort(buffer.begin(), buffer.end(),
                     [](const Record& a, const Record& b) { return a.str_key < b.str_key; });
            }
            string fname = temp_filename(part++);
            ofstream out(fname, ios::out | ios::trunc);
            if (!out) throw runtime_error("Не могу создать временный файл");
            out << header << "\n";
            for (const auto& r : buffer) {
                out << r.line << "\n";
            }
            temp_files.push_back(fname);
            buffer.clear();
            used_mem = 0;
        }
    }

    if (!buffer.empty()) {
        if (numeric_key) {
            sort(buffer.begin(), buffer.end(),
                 [](const Record& a, const Record& b) { return a.num_key < b.num_key; });
        } else {
            sort(buffer.begin(), buffer.end(),
                 [](const Record& a, const Record& b) { return a.str_key < b.str_key; });
        }
        string fname = temp_filename(part++);
        ofstream out(fname, ios::out | ios::trunc);
        if (!out) throw runtime_error("Не могу создать временный файл");
        out << header << "\n";
        for (const auto& r : buffer) {
            out << r.line << "\n";
        }
        temp_files.push_back(fname);
    }

    return temp_files;
}

struct HeapNode {
    string line;
    double num_key;
    string str_key;
    int file_index;
    long long counter;
};

struct CompareNode {
    bool numeric;
    bool operator()(const HeapNode& a, const HeapNode& b) const {
        if (numeric) {
            if (a.num_key != b.num_key) return a.num_key > b.num_key;
        } else {
            if (a.str_key != b.str_key) return a.str_key > b.str_key;
        }
        return a.counter > b.counter;
    }
};

void merge_group(const vector<string>& input_files, const string& output_file,
                 bool numeric, const string& header) {
    vector<ifstream> files;
    for (const auto& fname : input_files) {
        files.emplace_back(fname);
        if (!files.back().is_open())
            throw runtime_error("Не удалось открыть временный файл для слияния");
        string dummy;
        getline(files.back(), dummy);
    }

    priority_queue<HeapNode, vector<HeapNode>, CompareNode> pq({numeric});
    vector<bool> active(files.size(), true);
    long long counter = 0;

    for (size_t i = 0; i < files.size(); ++i) {
        string line;
        if (getline(files[i], line)) {
            trim_crlf(line);
            if (!line.empty()) {
                Record rec = make_record(line, key_index, numeric);
                pq.push({line, rec.num_key, rec.str_key, (int)i, counter++});
            } else {
                active[i] = false;
            }
        } else {
            active[i] = false;
        }
    }

    ofstream out(output_file, ios::out | ios::trunc);
    if (!out) throw runtime_error("Не могу создать выходной файл слияния");
    out << header << "\n";

    while (!pq.empty()) {
        HeapNode node = pq.top(); pq.pop();
        out << node.line << "\n";

        int idx = node.file_index;
        if (active[idx]) {
            string next_line;
            if (getline(files[idx], next_line)) {
                trim_crlf(next_line);
                if (!next_line.empty()) {
                    Record rec = make_record(next_line, key_index, numeric);
                    pq.push({next_line, rec.num_key, rec.str_key, idx, counter++});
                } else {
                    active[idx] = false;
                }
            } else {
                active[idx] = false;
            }
        }
    }
}

void multi_pass_merge(vector<string>& runs, const string& final_output,
                      const string& header, bool numeric, int merge_k = 16) {
    int pass = 1;
    while (runs.size() > 1) {
        vector<string> new_runs;
        for (size_t i = 0; i < runs.size(); i += merge_k) {
            size_t end = min(i + (size_t)merge_k, runs.size());
            vector<string> group(runs.begin() + i, runs.begin() + end);
            string out_name = temp_prefix + "merge_pass" + to_string(pass) + "_" + to_string(i) + ".csv";
            merge_group(group, out_name, numeric, header);
            new_runs.push_back(out_name);
            for (const auto& f : group) remove(f.c_str());
        }
        runs = std::move(new_runs);
        ++pass;
    }
    if (runs.size() == 1) {
        ifstream src(runs[0], ios::binary);
        ofstream dst(final_output, ios::binary | ios::trunc);
        dst << src.rdbuf();
        src.close();
        dst.close();
        remove(runs[0].c_str());
    }
}

void external_sort(const string& input_file, const string& output_file,
                   int key_idx, bool numeric, size_t chunk_mb) {
    chunk_bytes = chunk_mb * 1024 * 1024;
    key_index = key_idx;
    numeric_key = numeric;

    auto t0 = high_resolution_clock::now();

    auto t1 = high_resolution_clock::now();
    vector<string> runs = split_into_runs(input_file);
    auto t2 = high_resolution_clock::now();
    double split_time = duration<double>(t2 - t1).count();

    auto t3 = high_resolution_clock::now();
    string header;
    if (!runs.empty()) {
        ifstream first(runs[0]);
        getline(first, header);
        trim_crlf(header);
    }
    multi_pass_merge(runs, output_file, header, numeric, 16);
    auto t4 = high_resolution_clock::now();
    double merge_time = duration<double>(t4 - t3).count();

    double total_time = duration<double>(t4 - t0).count();

    cout << "split: " << split_time << "s\n";
    cout << "merge: " << merge_time << "s\n";
    cout << "total: " << total_time << "s\n";
}

int main(int argc, char* argv[]) {
    ios::sync_with_stdio(false);
    cin.tie(nullptr);

    string input_file = "films.csv";
    string output_file = "sorted_cpp.txt";
    int key_idx = 1;
    size_t chunk_mb = 80;
    bool numeric = false;

    for (int i = 1; i < argc; ++i) {
        string arg = argv[i];
        if (arg == "--in" && i+1 < argc) input_file = argv[++i];
        else if (arg == "--out" && i+1 < argc) output_file = argv[++i];
        else if (arg == "--key" && i+1 < argc) {
            string key_name = argv[++i];
            if      (key_name == "film_id")        { key_idx = 0; numeric = true;  }
            else if (key_name == "title")          { key_idx = 1; numeric = false; }
            else if (key_name == "studio")         { key_idx = 2; numeric = false; }
            else if (key_name == "genre")          { key_idx = 3; numeric = false; }
            else if (key_name == "release_year")   { key_idx = 4; numeric = true;  }
            else if (key_name == "cost")           { key_idx = 5; numeric = true;  }
            else if (key_name == "revenue")        { key_idx = 6; numeric = true;  }
            else if (key_name == "critic_score")   { key_idx = 7; numeric = true;  }
            else if (key_name == "audience_score") { key_idx = 8; numeric = true;  }
            else {
                cerr << "Неизвестный ключ: " << key_name << endl;
                return 1;
            }
        }
        else if (arg == "--chunk-mb" && i+1 < argc) chunk_mb = stoul(argv[++i]);
    }

    external_sort(input_file, output_file, key_idx, numeric, chunk_mb);
    return 0;
}