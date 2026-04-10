import os
import pandas as pd
import cv2
import base64
import json
import fitz  
import requests

# -------------------------------
# Configuration
# -------------------------------
OLLAMA_API_URL = "http://localhost:11434/api/chat" 
LOCAL_MODEL_NAME = "qwen3-vl:235b-cloud" 

LOCAL_PIPELINE_PATH = r"C:\Users\gabriel.mejia-rivas\Documents\Pipeline\Drawings_To_Process"
EXCEL_FILE_PATH = r"C:\Users\gabriel.mejia-rivas\Documents\Pipeline\Commodity_Search.xlsm"
OUTPUT_EXCEL_PATH = r"C:\Users\gabriel.mejia-rivas\Documents\Pipeline\Commodity_Search_UPDATED.xlsx"
OUTPUT_EXCEL_PATH = r"C:\Users\gabriel.mejia-rivas\Documents\Pipeline\Commodity_Search_UPDATED.xlsx"
HASH_FILE = r"C:\Users\gabriel.mejia-rivas\Documents\Pipeline\master_hash.json"

# -------------------------------
# 1. Image Conversion Engine
# -------------------------------
def encode_image_on_the_fly(file_path):
    ext = os.path.splitext(file_path)[1].lower()

    if ext == '.pdf':
        try:
            pdf_document = fitz.open(file_path)
            page = pdf_document[0]
            pix = page.get_pixmap(matrix=fitz.Matrix(300/72, 300/72))
            img_bytes = pix.tobytes("jpeg")
            return base64.b64encode(img_bytes).decode('utf-8')
        except Exception as e:
            raise ValueError(f"Error converting PDF: {e}")

    elif ext in ['.tif', '.tiff', '.jpg', '.jpeg', '.png']:
        img = cv2.imread(file_path)
        if img is None:
            raise ValueError(f"Error: Could not load image at {file_path}")
        encode_param = [int(cv2.IMWRITE_JPEG_QUALITY), 95]
        success, buffer = cv2.imencode('.jpg', img, encode_param)
        return base64.b64encode(buffer).decode('utf-8')
    else:
        raise ValueError(f"Unsupported AI format: {ext}")

# -------------------------------
# 2. AI Screw & Capscrew Extraction (Ollama Cloud)
# -------------------------------
def extract_screw_data(image_path):
    try:
        base64_image = encode_image_on_the_fly(image_path)
    except Exception as e:
        print(f"   ❌ Image Error: {e}")
        return None

    prompt_text = prompt_text = """
    You are an expert mechanical engineer digitizing legacy manufacturing drawings.
    Analyze this drawing and extract the data into a strict JSON format. Do not use markdown.
    
    You are extracting specifications for screws and capscrews. 
    Pay special attention to CHARTED DRAWINGS (matrices/tables). 
    
    STEP 1: Find the global specifications usually located in the title block or general notes (Material, Grade, Finish, Head Style, Drive Type, Thread Size).
    STEP 2: Find the main table/chart. Scan EVERY SINGLE ROW to the bottom. 
    STEP 3: For every part number in the table, extract its specific Length.
    STEP 4: Combine the global specs with the specific Length for every single part number found in the chart.
    
    Return ONLY a JSON object exactly matching this structure. Use the actual part number from the drawing as the key inside "parts".
    {
      "parts": {
        "PART_NUMBER_HERE": {
          "Thread_Size": "...",
          "Length": "...",
          "Head_Style": "...",
          "Drive_Type": "...",
          "Material": "...",
          "Grade_or_Class": "...",
          "Finish": "..."
        }
      }
    }
    """

    payload = {
        "model": LOCAL_MODEL_NAME,
        "messages": [
            {
                "role": "user",
                "content": prompt_text,
                "images": [base64_image]
            }
        ],
        "stream": False,          
        "options": {
            "temperature": 0.0,      
            "num_predict": 4096 
        }
    }

    try:
        response = requests.post(OLLAMA_API_URL, json=payload, timeout=None)
        response.raise_for_status() 
        
        response_data = response.json()
        raw_json_string = response_data.get("message", {}).get("content", "")
        
        clean_json_string = raw_json_string.replace('```json', '').replace('```', '').strip()
        return json.loads(clean_json_string)

    except Exception as e:
        print(f"   ❌ AI Extraction Failed: {e}")
        return None

# -------------------------------
# 3. Hash Checkpoint System
# -------------------------------
def load_checkpoint():
    if os.path.exists(HASH_FILE):
        with open(HASH_FILE, 'r') as f:
            return json.load(f)
    return {}

def save_checkpoint(data_hash):
    with open(HASH_FILE, 'w') as f:
        json.dump(data_hash, f, indent=4)

# -------------------------------
# 4. The Main Loop 
# -------------------------------
def process_drawings(folder_path):
    print("\n--- PHASE 2: VISUAL ANALYSIS (OLLAMA CLOUD) ---")
    master_hash = load_checkpoint()

    files = [f for f in os.listdir(folder_path) if os.path.isfile(os.path.join(folder_path, f))]
    
    for index, filename in enumerate(files, start=1):
        ext = os.path.splitext(filename)[1].lower()
        
        if ext == '.plt':
            print(f"[{index}/{len(files)}] ⏭️ Skipping {filename} (Needs PDF conversion)")
            continue

        base_dwg = filename.split('_')[0].split('.')[0].upper()
        
        if base_dwg in master_hash:
            print(f"[{index}/{len(files)}] ⏭️ Skipping {filename} (Already in Checkpoint Hash)")
            continue
            
        print(f"\n[{index}/{len(files)}] 🔍 Analyzing: {filename}")
        file_path = os.path.join(folder_path, filename)

        print(f"   🧠 Uploading securely to {LOCAL_MODEL_NAME}...")
        ai_data = extract_screw_data(file_path)
        
        if ai_data:
            master_hash[base_dwg] = ai_data
            save_checkpoint(master_hash) 
            parts_found = len(ai_data.get('parts', {}))
            print(f"   ✅ Success! Found {parts_found} parts.")

    return master_hash

# -------------------------------
# 5. The Excel Data Merge
# -------------------------------
def merge_data_to_excel(excel_path, sheet_name, output_path, master_hash):
    print("\n--- PHASE 3: DATA MERGE ---")
    print(f"Reading original Excel file...")
    df = pd.read_excel(excel_path, sheet_name=sheet_name)
    
    df['Extracted_Material'] = ""
    df['Extracted_Length'] = ""
    df['Extracted_Width'] = ""
    df['Extracted_Thickness'] = ""
    df['Extracted_Shape'] = ""

    match_count = 0

    for index, row in df.iterrows():
        part_num = str(row['part number']).strip().upper()
        raw_dwg = str(row['drawing number']).strip().upper()
        
        if raw_dwg == 'NAN': continue
            
        dwg_list = [d.strip() for d in raw_dwg.split()]
        
        for dwg in dwg_list:
            if dwg in master_hash:
                drawing_data = master_hash[dwg]
                parts_dict = drawing_data.get('parts', {})
                
                if part_num in parts_dict:
                    part_specs = parts_dict[part_num]
                    df.at[index, 'Extracted_Material'] = part_specs.get('Material', '')
                    df.at[index, 'Extracted_Length'] = part_specs.get('Length', '')
                    df.at[index, 'Extracted_Width'] = part_specs.get('Width', '')
                    df.at[index, 'Extracted_Thickness'] = part_specs.get('Thickness', '')
                    df.at[index, 'Extracted_Shape'] = part_specs.get('Shape', '')
                    match_count += 1
                break 

    df.to_excel(output_path, index=False)
    print(f"🎉 Pipeline Complete! Mapped data for {match_count} screw/capscrew parts.")
    print(f"💾 Saved updated database to: {output_path}")

# --- Start the Engine ---
if __name__ == "__main__":
    final_hash = process_drawings(LOCAL_PIPELINE_PATH)
    merge_data_to_excel(EXCEL_FILE_PATH, SHEET_NAME, OUTPUT_EXCEL_PATH, final_hash)