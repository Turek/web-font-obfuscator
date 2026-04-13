import random
from fontTools.ttLib import TTFont

def create_obfuscated_font(input_font, output_font, secret_text):
    font = TTFont(input_font)
    
    unique_chars = list(set(secret_text))
    
    # Generate replacements using printable ASCII characters, excluding the ones in the email
    available_replacements = [chr(i) for i in range(33, 127) if chr(i) not in unique_chars]
    random.shuffle(available_replacements)
    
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

    font.save(output_font)

    # Generate the string to insert into HTML
    obfuscated_string = "".join([replacement_map[c] for c in secret_text])
    
    print(f"Generated: {output_font}")
    print(f"Put this in your HTML: {obfuscated_string}")

# Configuration
input_file = "Inter-Regular.ttf" 
output_file = "Inter-Secure.ttf"
email = "contact@yourdomain.com"

create_obfuscated_font(input_file, output_file, email)

