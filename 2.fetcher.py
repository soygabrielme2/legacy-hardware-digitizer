import os
import re
import shutil
import pandas as pd
# -------------------------------
# Configuration
# -------------------------------
ALLOWED_EXTS = ('.plt', '.pdf', '.tif', '.tiff')
EXT_PRIORITY = {'.pdf': 0, '.tif': 1, '.tiff': 1, '.plt': 2}
SHARED_DRIVE_PATH = r"V:\\"
LOCAL_PIPELINE_PATH = r"C:\Users\gabriel.mejia-rivas\Documents\Pipeline\Drawings_To_Process"
EXCEL_FILE_PATH = r"C:\Users\gabriel.mejia-rivas\Documents\Pipeline\Commodity_Search.xlsm"
SHEET_NAME = "LKITMLLC"
#DO NOT CAPITALIZE
EXCLUDED_FOLDERS = {
   '_change pending', '_eng_reference', '_plant_reference','tooling', 'tooling okm'
}
# -------------------------------
# Maintenance
# -------------------------------
def empty_local_folder(folder_path):
   if not os.path.exists(folder_path):
       return
   print(f"\n--- SWEEPING OLD FILES FROM: {folder_path} ---")
   for filename in os.listdir(folder_path):
       file_path = os.path.join(folder_path, filename)
       try:
           if os.path.isfile(file_path):
               os.remove(file_path)
       except Exception as e:
           print(f"🚨 ERROR: Could not delete {filename}! (Error: {e})")
# -------------------------------
# Pandas Extraction
# -------------------------------
def get_unique_drawings(excel_path, sheet_name):
   print(f"Reading Excel file: {excel_path}...")
   df = pd.read_excel(excel_path, sheet_name=sheet_name)
   df['part number'] = df['part number'].astype(str).str.strip()
   df['drawing number'] = df['drawing number'].astype(str).str.strip()
   drawing_counts = df['drawing number'].value_counts().to_dict()
   df['dwg_popularity'] = df['drawing number'].map(drawing_counts)
   df_sorted = df.sort_values(by=['part number', 'dwg_popularity'], ascending=[True, False])
   df_deduped = df_sorted.drop_duplicates(subset=['part number'], keep='first')
   print(f"Data cleaned! Reduced from {len(df)} raw rows to {len(df_deduped)} unique parts.")
   raw_drawings = df_deduped['drawing number'].tolist()
   unique_drawings = set()
   for item in raw_drawings:
       if item == 'nan': continue
       split_numbers = item.split()
       for num in split_numbers:
           clean_num = num.strip()
           if clean_num:
               unique_drawings.add(clean_num)
   drawing_list = list(unique_drawings)
   print(f"Extracted {len(drawing_list)} UNIQUE drawing numbers to fetch.")
   return drawing_list
# -------------------------------
# Core Revision Logic
# -------------------------------
def extract_revision(filename: str) -> str | None:
   stem = os.path.splitext(os.path.basename(filename))[0]
   m = re.search(r'(?i)[\s._-](?:rev|r)[\s._-]*([A-Z0-9]+)\s*$', stem)
   if m: return m.group(1).upper()
   m = re.search(r'(?i)[\s._-]([A-Z]+[0-9]*)\s*$', stem)
   if m: return m.group(1).upper()
   m = re.search(r'(?i)[\s._-]([0-9]+)\s*$', stem)
   if m: return m.group(1).upper()
   return None
def rev_score(rev: str | None) -> int:
   if not rev: return -1
   m = re.fullmatch(r'([A-Z]+)([0-9]*)', rev)
   if m:
       letters, digits = m.groups()
       base = 0
       for ch in letters: base = base * 26 + (ord(ch) - 64)
       score = base * 1000
       if digits: score += int(digits)
       return score + 1000
   if rev.isdigit(): return int(rev)
   return 0
# -------------------------------
# Drive Scanning & Fetching
# -------------------------------
def build_drive_index(search_directory):
   print(f"\nIndexing shared drive: {search_directory}")
   print("Applying the Nuclear Filter...")
   file_index = []
   for root_dir, dirs, files in os.walk(search_directory):
       normalized_path = root_dir.replace('/', '\\').lower()
       path_chunks = [chunk.strip() for chunk in normalized_path.split('\\')]
       # 1. Check if the current absolute path contains any bad words
       if any(bad_folder in path_chunks for bad_folder in EXCLUDED_FOLDERS) or 'tooling' in normalized_path:
           dirs[:] = [] # Force os.walk to stop digging deeper here
           continue # Skip to the next folder branch
       # 2. Prevent os.walk from entering bad sub-folders in the future
       for i in range(len(dirs) - 1, -1, -1):
           clean_dir = dirs[i].strip().lower()
           if clean_dir in EXCLUDED_FOLDERS or 'tooling' in clean_dir:
               del dirs[i]
       # 3. If we survived, index the files!
       for file in files:
           if file.lower().endswith(ALLOWED_EXTS):
               file_index.append((root_dir, file))
   # Our sneaky tracker to verify
   leaks = [f for path, f in file_index if 'tooling' in path.lower()]
   if leaks:
       print(f"\n🚨 RED ALERT: {len(leaks)} Tooling files bypassed the filter!")
   else:
       print(f"\n✅ SUCCESS: Zero Tooling files in index!")
   print(f"Index complete! Found {len(file_index)} safe drawings.")
   return file_index
def fetch_latest_drawings(drawing_list, drive_index, local_target_dir):
   os.makedirs(local_target_dir, exist_ok=True)
   found_count = 0
   missing_drawings = []
   print(f"\nSearching drive for {len(drawing_list)} unique drawings...")
   for drawing in drawing_list:
       search_term = drawing.lower()
       matches = []
       for root_dir, file in drive_index:
           # ---> UPDATED ACCURATE SEARCH ALGORITHM HERE <---
           filename_no_ext = os.path.splitext(file)[0].lower()
           if filename_no_ext.startswith(search_term):
               remainder = filename_no_ext[len(search_term):]
               # Check if it's a true boundary match (no trailing digits)
               if not remainder or not remainder[0].isdigit():
                   rev = extract_revision(file)
                   ext = os.path.splitext(file)[1].lower()
                   matches.append({
                       "path": os.path.join(root_dir, file),
                       "file": file,
                       "ext": ext,
                       "rev": rev,
                       "rev_score": rev_score(rev)
                   })
       if not matches:
           missing_drawings.append(drawing)
           continue
       matches.sort(key=lambda m: (-m["rev_score"], EXT_PRIORITY.get(m["ext"], 99), m["file"].lower()))
       best_match = matches[0]
       print(f"✅ Copying: {best_match['file']}")
       print(f"   ↳ Source: {best_match['path']}")
       try:
           shutil.copy2(best_match["path"], os.path.join(local_target_dir, best_match["file"]))
           found_count += 1
       except Exception as e:
           print(f"⚠️ Failed to copy {best_match['file']}: {e}")
   print("\n--- FETCH COMPLETE ---")
   print(f"Successfully downloaded: {found_count} / {len(drawing_list)} drawings.")
   if missing_drawings:
       print(f"Could not locate {len(missing_drawings)} drawings on the network.")
# --- Start the Engine ---
if __name__ == "__main__":
   empty_local_folder(LOCAL_PIPELINE_PATH)
   drawings_to_fetch = get_unique_drawings(EXCEL_FILE_PATH, SHEET_NAME)
   network_index = build_drive_index(SHARED_DRIVE_PATH)
   fetch_latest_drawings(drawings_to_fetch, network_index, LOCAL_PIPELINE_PATH)