"""
Cross-validate merged_all.json against all source JSON files.
Remove phantom entries that don't belong to any year they claim.
Also merge any remaining content duplicates.
"""
import json
import re
import os
import unicodedata

SOURCE_FILES = {
    2017: 'ISI-PCA-2017.json',
    2018: 'ISI-PCA-2018.json',
    2019: 'ISI-PCA-2019.json',
    2020: 'ISI-PCA-2020.json',
    2021: 'ISI-PCA-2021.json',
    2023: 'ISI-PCA-2023.json',
    2024: 'ISI-PCA-2024.json',
    2025: 'ISI-PCA-2025.json',
    2026: 'ISI-PCA-2026.json',
}

def normalize_text(s):
    if not s:
        return ''
    s = unicodedata.normalize('NFC', s)
    s = s.lower()
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r'[.,;:!?\'"()\[\]{}\\$]', '', s)
    return s

def content_key(q):
    text = normalize_text(q.get('content', {}).get('questionText', ''))
    opts = q.get('content', {}).get('options', {})
    opts_str = '|'.join(normalize_text(str(v)) for k, v in sorted(opts.items()))
    return (text, opts_str)

def main():
    # Load all source files
    source_keys = {}  # year -> set of content keys
    for year, fname in SOURCE_FILES.items():
        if os.path.exists(fname):
            src = json.load(open(fname, encoding='utf-8'))
            source_keys[year] = set(content_key(q) for q in src)
            print(f"  Loaded {year}: {len(src)} questions")
        else:
            print(f"  Missing: {fname}")

    data = json.load(open('merged_all.json', encoding='utf-8'))
    print(f"\nInput: {len(data)} entries")

    # For years we have source files, validate which entries are legitimate
    # An entry claiming year Y is legitimate if its content matches any question in source Y
    # OR if its IDs come from a non-PCA source (MMA, MIII etc.) — those we trust
    
    def is_pca_only(q):
        """True if all atoms in the id are pca-YEAR style."""
        atoms = q['id'].split('&')
        return all(re.match(r'isi-pca-\d{4}-', a.strip()) for a in atoms)

    removed = []
    kept = []

    for q in data:
        years = q.get('years', [])
        # Check each claimed year
        bad_years = []
        for y in years:
            if y in source_keys:
                # We have a source for this year, validate
                ck = content_key(q)
                if ck[0] and ck not in source_keys[y]:
                    bad_years.append(y)

        if bad_years:
            # Remove bad years from the entry
            new_years = [y for y in years if y not in bad_years]
            if new_years:
                q['years'] = new_years
                q['metadata']['occurrenceCount'] = len(new_years)
                q['metadata']['isRepeating'] = len(new_years) > 1
                kept.append(q)
                print(f"  Fixed years on {q['id']}: removed {bad_years}")
            else:
                # No valid years left — check if it has any year from non-source files
                removed.append(q)
                print(f"  REMOVED phantom: {q['id']} (claimed {years})")
        else:
            kept.append(q)

    print(f"\nRemoved {len(removed)} phantom entries")
    print(f"Remaining: {len(kept)} entries")

    # Final content dedup pass
    key_to_idx = {}
    result = []
    merge_count = 0
    for q in kept:
        ck = content_key(q)
        if not ck[0]:
            result.append(q)
            continue
        if ck in key_to_idx:
            idx = key_to_idx[ck]
            base = result[idx]
            all_years = sorted(set(base.get('years', []) + q.get('years', [])))
            base['years'] = all_years
            base_atoms = set(base['id'].split('&'))
            dup_atoms = set(q['id'].split('&'))
            base['id'] = '&'.join(sorted(base_atoms | dup_atoms))
            base['metadata']['occurrenceCount'] = len(all_years)
            base['metadata']['isRepeating'] = len(all_years) > 1
            result[idx] = base
            merge_count += 1
        else:
            key_to_idx[ck] = len(result)
            result.append(q)

    print(f"Content-merged additional {merge_count} duplicates")
    print(f"Final: {len(result)} entries")

    # Year breakdown
    year_counts = {}
    for q in result:
        for y in q.get('years', []):
            year_counts[y] = year_counts.get(y, 0) + 1
    print("\nYear breakdown:")
    for y, c in sorted(year_counts.items()):
        print(f"  {y}: {c}")

    with open('merged_all.json', 'w', encoding='utf-8') as f:
        json.dump(result, f, ensure_ascii=False, indent=2)
    print("\nSaved merged_all.json")

if __name__ == "__main__":
    main()
