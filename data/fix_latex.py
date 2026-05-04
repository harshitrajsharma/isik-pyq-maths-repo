import re
import json

def fix_latex():
    with open('merged_all.json', 'r', encoding='utf-8') as f:
        text = f.read()

    # Fix evaluated escape characters from python strings
    text = text.replace('\\u0007', 'a')
    text = text.replace('\\u0008', 'b')
    text = text.replace('\\u0009', 't')
    text = text.replace('\\u000b', 'v')
    text = text.replace('\\u000c', 'f')
    text = text.replace('\\u000d', 'r')
    
    # Also fix explicit \x07 if any
    text = text.replace('\\x07', 'a')
    text = text.replace('\\x08', 'b')
    
    # Fix double-escaped latex commands. 
    # \\\\gamma in JSON string means 4 backslashes. We want \\gamma (2 backslashes).
    # In regex, r'\\\\\\\\([a-zA-Z])' matches 4 backslashes followed by a letter.
    # We replace it with r'\\\\\1' which puts 2 backslashes followed by the letter.
    old_text = ""
    while old_text != text:
        old_text = text
        text = re.sub(r'\\\\\\\\([a-zA-Z])', r'\\\\\1', text)
        
    # Fix any occurrences of a literal backslash followed by 'gamma' but missing the second backslash?
    # Wait, if the string has `gamma` but should be `\\gamma`. Let's assume the deduplication script handled some.
    # But let's check if the file is still valid JSON.
    try:
        json.loads(text)
        with open('merged_all.json', 'w', encoding='utf-8') as f:
            f.write(text)
        print("Successfully fixed and saved merged_all.json")
    except Exception as e:
        print("Error: The resulting text is not valid JSON!", e)

if __name__ == "__main__":
    fix_latex()
