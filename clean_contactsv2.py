import pandas as pd
import re
import os
from tqdm import tqdm

# Set your input and output file names here
input_file = 'contacts (1).csv'
output_file = 'cleaned_contacts.csv'

def clean_contacts_data(file_path, output_path):
    if not os.path.exists(file_path):
        print(f"Error: The file '{file_path}' was not found in the current directory.")
        return

    print("\n" + "="*50)
    print("   STARTING DATA CLEANING & VALIDATION")
    print("="*50)
    
    # STEP 1: Loading Data
    print("\n[1/6] Loading dataset into memory...")
    df = pd.read_csv(file_path)
    original_rows, original_cols = df.shape
    print(f"      -> Successfully loaded {original_rows} rows and {original_cols} columns.")

    # STEP 2: Removing Unnecessary Data
    print("\n[2/6] Scanning for and removing empty columns & duplicate rows...")
    df = df.dropna(axis=1, how='all')
    empty_cols_dropped = original_cols - df.shape[1]
    
    df = df.drop_duplicates()
    duplicates_dropped = original_rows - df.shape[0]
    print(f"      -> Dropped {empty_cols_dropped} empty columns.")
    print(f"      -> Dropped {duplicates_dropped} duplicate rows.")

    # STEP 3: Sanitizing Text
    print("\n[3/6] Sanitizing text (Converting to UPPERCASE & stripping emojis)...")
    
    def sanitize_text(text):
        if pd.isna(text):
            return text
        text = str(text)
        # Encode and decode to strip emojis and non-ASCII symbols
        text = text.encode('ascii', 'ignore').decode('ascii')
        return text.upper().strip()

    # Iterate over columns with a tqdm progress bar
    for col in tqdm(df.columns, desc="      Processing Columns", unit="col", colour='cyan'):
        df[col] = df[col].apply(sanitize_text)

    # STEP 4: Formatting Phone Numbers
    print("\n[4/6] Standardizing phone numbers to International format...")
    phone_cols = [col for col in df.columns if 'PHONE' in col.upper()]
    
    def fix_numbers(phone):
        if pd.isna(phone): 
            return phone
        
        phone = str(phone)
        digits = re.sub(r'[^\d]', '', phone)
        
        # Standard 10-digit Indian Mobile
        if len(digits) == 10:
            return f"+91 {digits[:5]} {digits[5:]}"
        # Indian mobile already prefixed with 91
        elif len(digits) == 12 and digits.startswith('91'):
            return f"+91 {digits[2:7]} {digits[7:]}"
        # Indian Landline (starts with 0) -> Convert to +91 international
        elif len(digits) == 11 and digits.startswith('0'):
            return f"+91 {digits[1:6]} {digits[6:]}"
        else:
            # If it already has a '+' it is likely a valid international number
            if '+' in phone:
                return '+' + digits
            else:
                # Leave it raw; it will be caught by the validation step
                return digits

    if phone_cols:
        for col in tqdm(phone_cols, desc="      Formatting Phones ", unit="col", colour='green'):
            df[col] = df[col].apply(fix_numbers)
    else:
        print("      -> No columns with the word 'Phone' were found.")

    # STEP 5: Validating International Format & Flagging Incorrect Names
    print("\n[5/6] Validating formats and flagging INCORRECT contacts...")
    
    def is_valid_international(phone):
        if pd.isna(phone) or str(phone).strip() == '':
            return True # Empty is ignored, not penalized
        
        parts = str(phone).split('/')
        for part in parts:
            p = part.replace(' ', '').strip()
            # Must start with '+' and contain 8 to 15 digits (E.164 standard)
            if not re.match(r'^\+\d{8,15}$', p):
                return False
        return True

    # Identify the primary name column to prefix (defaults to 'First Name')
    name_col = 'First Name' if 'First Name' in df.columns else df.columns[0]
    
    incorrect_count = 0
    
    # Iterate rows to check phone validity
    for idx in tqdm(df.index, desc="      Validating Rows   ", unit="row", colour='yellow'):
        is_correct = True
        for col in phone_cols:
            if not is_valid_international(df.at[idx, col]):
                is_correct = False
                break
        
        if not is_correct:
            incorrect_count += 1
            current_name = df.at[idx, name_col]
            
            if pd.isna(current_name) or str(current_name).strip() == '':
                df.at[idx, name_col] = 'INCORRECT'
            else:
                # Ensure we don't prefix it twice if the script is run multiple times
                if not str(current_name).startswith('INCORRECT'):
                    df.at[idx, name_col] = 'INCORRECT ' + str(current_name)

    print(f"      -> Flagged {incorrect_count} contacts with invalid/short-code numbers.")

    # STEP 6: Saving Data
    print(f"\n[6/6] Saving the cleaned data...")
    df.to_csv(output_path, index=False)
    print(f"      -> File saved securely to '{output_path}'.")
    
    # Summary
    print("\n" + "="*50)
    print("   CLEANING COMPLETE! SUMMARY:")
    print("="*50)
    print(f"      Original Size    : {original_rows} rows, {original_cols} columns")
    print(f"      Final Size       : {df.shape[0]} rows, {df.shape[1]} columns")
    print(f"      Flagged Contacts : {incorrect_count} marked as INCORRECT")
    print("="*50 + "\n")

if __name__ == "__main__":
    clean_contacts_data(input_file, output_file)