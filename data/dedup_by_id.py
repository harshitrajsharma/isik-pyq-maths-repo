"""
Robust deduplication: treats each year-specific question ID as a unique atom.
If atom already exists in a composite ID entry, the standalone entry is merged into it.
"""
import json
import re

def normalize_id_atom(atom):
    """Normalize a single id atom: lowercase, zero-pad question number."""
    atom = atom.strip().lower()
    return re.sub(r'-q0*(\d+)$', lambda m: f'-q{int(m.group(1)):02d}', atom)

def get_atoms(qid):
    """Split composite id into normalized atoms."""
    return set(normalize_id_atom(p) for p in qid.split('&'))

def merge_into(base, dup):
    """Merge dup into base, combining years and atoms."""
    all_years = sorted(set(base.get('years', []) + dup.get('years', [])))
    base['years'] = all_years

    base_atoms = get_atoms(base['id'])
    dup_atoms = get_atoms(dup['id'])
    merged_atoms = sorted(base_atoms | dup_atoms)
    base['id'] = '&'.join(merged_atoms)

    base['metadata']['occurrenceCount'] = len(all_years)
    base['metadata']['isRepeating'] = len(all_years) > 1
    return base

def main():
    with open('merged_all.json', 'r', encoding='utf-8') as f:
        data = json.load(f)

    print(f"Input: {len(data)} entries")

    # Build atom -> entry index map
    # One atom can only belong to one entry
    atom_to_idx = {}  # atom -> index in result list
    result = []
    merge_count = 0

    for q in data:
        atoms = get_atoms(q['id'])

        # Find if any atom already exists
        matching_idxs = set()
        for atom in atoms:
            if atom in atom_to_idx:
                matching_idxs.add(atom_to_idx[atom])

        if not matching_idxs:
            # No match — new entry
            idx = len(result)
            result.append(q)
            for atom in atoms:
                atom_to_idx[atom] = idx
        else:
            # Merge into the first matching entry
            target_idx = min(matching_idxs)
            base = result[target_idx]
            base = merge_into(base, q)
            result[target_idx] = base
            # Update atom map for all atoms in merged result
            new_atoms = get_atoms(base['id'])
            for atom in new_atoms:
                atom_to_idx[atom] = target_idx
            merge_count += 1

    print(f"Merged {merge_count} duplicates")
    print(f"Output: {len(result)} entries")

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
