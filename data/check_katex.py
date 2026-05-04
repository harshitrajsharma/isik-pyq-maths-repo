import json
import re

def check_katex(filepath):
    try:
        with open(filepath, 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        issues = []
        for q in data:
            text = q.get('content', {}).get('questionText', '')
            options = q.get('content', {}).get('options', {})
            
            # Helper to check for mismatched delimiters
            def check_delimiters(s, q_id, context):
                # Count $
                dollar_count = s.count('$')
                # Count \( and \)
                open_paren = s.count('\\(')
                close_paren = s.count('\\)')
                # Count \[ and \]
                open_bracket = s.count('\\[')
                close_bracket = s.count('\\]')
                
                if dollar_count % 2 != 0:
                    issues.append(f"[{q_id}] {context}: Unmatched $ ({dollar_count})")
                if open_paren != close_paren:
                    issues.append(f"[{q_id}] {context}: Unmatched \\( \\) ({open_paren} vs {close_paren})")
                if open_bracket != close_bracket:
                    issues.append(f"[{q_id}] {context}: Unmatched \\[ \\] ({open_bracket} vs {close_bracket})")
            
            check_delimiters(text, q.get('id'), "Question")
            for k, v in options.items():
                if isinstance(v, str):
                    check_delimiters(v, q.get('id'), f"Option {k}")
                    
        print(f"Found {len(issues)} delimiter issues.")
        for i in issues[:20]:
            print(i)
        if len(issues) > 20:
            print("...")
            
    except Exception as e:
        print(f"Error: {e}")

if __name__ == "__main__":
    check_katex("merged_all.json")
