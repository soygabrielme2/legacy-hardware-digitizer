import os
import json
import pandas as pd

# -------------------------------
# Configuration
# -------------------------------

SHARED_DRIVE_PATH = r"C:\\Path\\To\\Shared\\Drive"
LOCAL_PIPELINE_PATH = r"your_pipeline_directory_path"
EXCEL_FILE_PATH = r"path_to_your_data_source"
SHEET_NAME = "path_to_your_sheet"
OUTPUT_EXCEL_PATH = r"path_to_output_UPDATED_spreadsheet.xlsx"
HASH_FILE = r"path_to_master_hash.json"

def standalone_merge():
    print("\n--- STANDALONE DATA MERGE UTILITY ---")

    # 1. Load the Hash Data
    if not os.path.exists(HASH_FILE):
        print(f"❌ Error: Could not find hash file at {HASH_FILE}")
        return

    print(f"Loading extracted data from: {os.path.basename(HASH_FILE)}...")
    with open(HASH_FILE, 'r') as f:
        master_hash = json.load(f)

    # 2. Load the Original Excel File
    print(f"Loading original Excel sheet '{SHEET_NAME}'...")
    try:
        df = pd.read_excel(EXCEL_FILE_PATH, sheet_name=SHEET_NAME)
    except Exception as e:
        print(f"❌ Error loading Excel file: {e}")
        return

    # 3. Create the new columns safely
    columns_to_add = [
        'Extracted_Material', 'Extracted_Length', 'Extracted_Width', 
        'Extracted_Thickness', 'Extracted_Shape'
    ]
    for col in columns_to_add:
        if col not in df.columns:
            df[col] = ""

    match_count = 0
    print("Mapping AI data to Excel rows...")

    # 4. Iterate and Merge
    for index, row in df.iterrows():
        # Safely cast to string to prevent float/NaN errors
        part_num = str(row.get('part number', '')).strip().upper()
        raw_dwg = str(row.get('drawing number', '')).strip().upper()
        
        if raw_dwg == 'NAN' or not raw_dwg:
            continue
            
        dwg_list = [d.strip() for d in raw_dwg.split()]
        
        for dwg in dwg_list:
            if dwg in master_hash:
                drawing_data = master_hash[dwg]
                parts_dict = drawing_data.get('parts', {})
                
                if part_num in parts_dict:
                    part_specs = parts_dict[part_num]
                    
                    # Use .get() to avoid crashing if a key is missing
                    df.at[index, 'Extracted_Material'] = part_specs.get('Material', '')
                    df.at[index, 'Extracted_Length'] = part_specs.get('Length', '')
                    df.at[index, 'Extracted_Width'] = part_specs.get('Width', '')
                    df.at[index, 'Extracted_Thickness'] = part_specs.get('Thickness', '')
                    df.at[index, 'Extracted_Shape'] = part_specs.get('Shape', '')
                    match_count += 1
                break 

    # 5. Save Output with Permission Handling
    print(f"Saving updated database...")
    try:
        df.to_excel(OUTPUT_EXCEL_PATH, index=False)
        print(f"\n🎉 Pipeline Complete! Mapped data for {match_count} screw/capscrew parts.")
        print(f"💾 Saved to: {OUTPUT_EXCEL_PATH}")
    except PermissionError:
        print(f"\n❌ PERMISSION ERROR: Could not save the file.")
        print(f"Make sure '{os.path.basename(OUTPUT_EXCEL_PATH)}' is completely CLOSED in Excel, then run this script again.")
    except Exception as e:
        print(f"\n❌ Unexpected error saving file: {e}")

if __name__ == "__main__":
    standalone_merge()