"""
Rebuild merged_all.json properly:
1. Start from all source PCA files (ground truth)
2. Keep old-era entries from the existing merged_all that have no source files
3. Deduplicate by content (normalized text + options)
4. Fix metadata: years, occurrenceCount, isRepeating
"""
import json
import re
import os
import unicodedata

# Source files — ground truth for these years
PCA_SOURCE_FILES = [
    ('ISI-PCA-2017.json', 2017),
    ('ISI-PCA-2018.json', 2018),
    ('ISI-PCA-2019.json', 2019),
    ('ISI-PCA-2020.json', 2020),
    ('ISI-PCA-2021.json', 2021),
    ('ISI-PCA-2023.json', 2023),
    ('ISI-PCA-2024.json', 2024),
    ('ISI-PCA-2025.json', 2025),
    ('ISI-PCA-2026.json', 2026),
]
SOURCE_YEARS = {y for _, y in PCA_SOURCE_FILES}

def normalize_text(s):
    if not s:
        return ''
    s = unicodedata.normalize('NFC', s)
    s = s.lower()
    s = re.sub(r'\\+', '', s)       # strip all backslashes (LaTeX commands vary)
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r'[.,;:!?\'"()\[\]{}$^_]', '', s)
    return s

def content_key(q):
    text = normalize_text(q.get('content', {}).get('questionText', ''))
    opts = q.get('content', {}).get('options', {})
    opts_str = '|'.join(normalize_text(str(v)) for k, v in sorted(opts.items()))
    return (text, opts_str)

def get_atoms(qid):
    return set(a.strip() for a in qid.split('&') if a.strip())

def merge_into(base, incoming):
    """Merge incoming into base."""
    all_years = sorted(set(base.get('years', []) + incoming.get('years', [])))
    base['years'] = all_years

    base_atoms = get_atoms(base['id'])
    inc_atoms = get_atoms(incoming['id'])
    base['id'] = '&'.join(sorted(base_atoms | inc_atoms))

    base['metadata']['occurrenceCount'] = len(all_years)
    base['metadata']['isRepeating'] = len(all_years) > 1
    return base

def main():
    # Step 1: Load current merged_all (for old-era data we have no source for)
    old_data = json.load(open('merged_all.json', encoding='utf-8'))
    
    # Separate old entries by whether they belong to source years
    old_era = []  # entries that only have years we have no source file for
    for q in old_data:
        years = q.get('years', [])
        # Keep if ALL years are NOT in our source files (truly old era)
        if not any(y in SOURCE_YEARS for y in years):
            old_era.append(q)

    print(f"Old-era entries (no source file): {len(old_era)}")

    # Step 2: Load all source files fresh
    source_entries = []
    for fname, year in PCA_SOURCE_FILES:
        if not os.path.exists(fname):
            print(f"  Missing: {fname}")
            continue
        src = json.load(open(fname, encoding='utf-8'))
        for q in src:
            if year not in q.get('years', []):
                q['years'] = [year]
            source_entries.append(q)
        print(f"  Loaded {fname}: {len(src)} questions")

    print(f"\nTotal source entries: {len(source_entries)}")

    # Step 3: Merge source entries by content (handle cross-year repeats)
    key_to_idx = {}
    result = []

    for q in source_entries:
        ck = content_key(q)
        if not ck[0]:
            result.append(q)
            continue
        if ck in key_to_idx:
            idx = key_to_idx[ck]
            result[idx] = merge_into(result[idx], q)
        else:
            key_to_idx[ck] = len(result)
            result.append(q)

    print(f"After source dedup: {len(result)} unique PCA questions")

    # Step 4: Add old-era entries (dedup against each other too)
    old_key_to_idx = {}
    old_result = []
    for q in old_era:
        ck = content_key(q)
        if not ck[0]:
            old_result.append(q)
            continue
        if ck in old_key_to_idx:
            idx = old_key_to_idx[ck]
            old_result[idx] = merge_into(old_result[idx], q)
        else:
            old_key_to_idx[ck] = len(old_result)
            old_result.append(q)

    print(f"After old-era dedup: {len(old_result)} old-era questions")

    # Step 5: Combine
    final = result + old_result
    print(f"\nFinal total: {len(final)} questions")

    # Year breakdown
    year_counts = {}
    for q in final:
        for y in q.get('years', []):
            year_counts[y] = year_counts.get(y, 0) + 1

    print("\nYear breakdown:")
    for y, c in sorted(year_counts.items()):
        print(f"  {y}: {c}")

    with open('merged_all.json', 'w', encoding='utf-8') as f:
        json.dump(final, f, ensure_ascii=False, indent=2)

    print("\nSaved merged_all.json")

if __name__ == "__main__":
    main()
