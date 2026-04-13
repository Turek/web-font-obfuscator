import random
from fontTools.ttLib import TTFont

def scramble_multiple(input_font, output_font, data_dict):
    # TTFont natively supports opening .woff2 files
    font = TTFont(input_font)
    
    # Combine all strings to find every unique character needed
    combined_text = "".join(data_dict.values())
    unique_chars = list(set(combined_text))
    
    # Use Extended Latin characters to ensure a large enough replacement pool
    available_replacements = [chr(i) for i in range(161, 500) if chr(i) not in unique_chars]
    random.shuffle(available_replacements)
    
    if len(unique_chars) > len(available_replacements):
        raise ValueError("Too many unique characters for the current replacement pool.")
        
    replacement_map = {char: available_replacements[i] for i, char in enumerate(unique_chars)}

    # Modify the character-to-glyph mapping tables
    for table in font['cmap'].tables:
        if table.isUnicode():
            cmap = table.cmap
            new_cmap = cmap.copy()
            
            for real_char, fake_char in replacement_map.items():
                real_code = ord(real_char)
                fake_code = ord(fake_char)
                
                # Map the fake character code to the visual shape of the real character
                if real_code in cmap:
                    new_cmap[fake_code] = cmap[real_code]
                    
            table.cmap = new_cmap

    # Ensure output is also compressed as WOFF2
    font.flavor = "woff2"
    font.save(output_font)

    print(f"Generated: {output_font}\n")
    print("Add these to your HTML:\n")
    
    for key, text in data_dict.items():
        obfuscated = "".join([replacement_map[c] for c in text])
        print(f"")
        print(f'<span class="secure-text">{obfuscated}</span>\n')

# Configuration - Now using WOFF2 for both input and output
input_file = "Inter-Regular.woff2" 
output_file = "Inter-Secure.woff2"

# Add your required fields here
secure_data = {
    "name": "Jane Doe",
    "email": "contact@yourdomain.com",
    "address": "123 Secure Ave, Tech City, 90210"
}

scramble_multiple(input_file, output_file, secure_data)

