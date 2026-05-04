import os
import json
import re

data_dir = r"c:\Users\sharm\Downloads\ques\data"
merged_file = os.path.join(data_dir, "merged_all.json")

new_files = [
    "ISI-PCA-2026.json",
    "ISI-PCA-2025.json",
    "ISI-PCA-2024.json",
    "ISI-PCA-2023.json",
    "ISI-PCA-2021.json",
    "ISI-PCA-2020.json",
    "ISI-PCA-2019.json",
    "ISI-PCA-2018.json",
    "ISI-PCA-2017.json"
]
# Remove duplicates if any (like 2019 being mentioned twice)
new_files = list(dict.fromkeys(new_files))

def clean_text(text):
    if not isinstance(text, str):
        return str(text)
    t = re.sub(r'\s+', '', text)
    t = t.replace('\\\\', '\\')
    return t.lower()

# Load existing merged data
with open(merged_file, 'r', encoding='utf-8') as f:
    merged_data = json.load(f)

# Build a lookup dictionary using cleaned text
merged_dict = {}
for q in merged_data:
    q_text = q.get("content", {}).get("questionText", "")
    key = clean_text(q_text)
    merged_dict[key] = q

total_new_added = 0
total_merged = 0

for filename in new_files:
    filepath = os.path.join(data_dir, filename)
    if not os.path.exists(filepath):
        print(f"Warning: File {filename} not found.")
        continue
        
    with open(filepath, 'r', encoding='utf-8') as f:
        try:
            new_data = json.load(f)
        except Exception as e:
            print(f"Error parsing {filename}: {e}")
            continue
            
    for q in new_data:
        q_text = q.get("content", {}).get("questionText", "")
        if not q_text:
            continue
            
        key = clean_text(q_text)
        
        # New question fields
        q_ids = set([i.strip() for i in str(q.get("id", "")).split("&") if i.strip()])
        q_years = set(q.get("years", []))
        
        if key in merged_dict:
            # Merge with existing
            existing = merged_dict[key]
            ex_ids = set([i.strip() for i in str(existing.get("id", "")).split("&") if i.strip()])
            ex_years = set(existing.get("years", []))
            
            ex_ids.update(q_ids)
            ex_years.update(q_years)
            
            existing["id"] = "&".join(sorted(list(ex_ids)))
            existing["years"] = sorted(list(ex_years))
            
            occ = max(len(existing["years"]), len(ex_ids), 1)
            existing["metadata"]["occurrenceCount"] = occ
            existing["metadata"]["isRepeating"] = occ > 1
            
            total_merged += 1
        else:
            # Add as new
            occ = max(len(q_years), len(q_ids), 1)
            q["metadata"]["occurrenceCount"] = occ
            q["metadata"]["isRepeating"] = occ > 1
            merged_dict[key] = q
            total_new_added += 1

# Convert back to list and write
final_list = list(merged_dict.values())

with open(merged_file, 'w', encoding='utf-8') as f:
    json.dump(final_list, f, indent=2)

print(f"Successfully processed {len(new_files)} new files.")
print(f"Added {total_new_added} brand new questions.")
print(f"Merged {total_merged} existing/duplicate questions.")
print(f"Total questions in merged_all.json now: {len(final_list)}")
