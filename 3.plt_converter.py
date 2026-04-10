
import os
import time
import subprocess
import pygetwindow as gw
import pyautogui

# --- Configuration ---
LOCAL_PIPELINE_PATH = r"C:\Users\gabriel.mejia-rivas\Documents\Pipeline\Drawings_To_Process"

CREO_VIEW_PATH = r"C:\Program Files\PTC\Creo 12.0.0.0\View Express\bin\pvexpress.exe"

def batch_convert_plts(folder_path):
    print(f"\n--- STARTING BATCH PLT CONVERSION ---")
    print("⚠️ HANDS OFF THE MOUSE AND KEYBOARD! ⚠️\n")
    
    # Find only the .plt files
    all_files = os.listdir(folder_path)
    plt_files = [f for f in all_files if f.lower().endswith('.plt')]
    
    if not plt_files:
        print("✅ No .plt files found! You are ready for AI extraction.")
        return

    print(f"Found {len(plt_files)} .plt files to convert.\n")

    for index, filename in enumerate(plt_files, start=1):
        file_path = os.path.join(folder_path, filename)
        base_name = os.path.splitext(filename)[0]
        output_pdf_path = os.path.join(folder_path, f"{base_name}.pdf")
        
        # Skip if we already successfully converted this one before
        if os.path.exists(output_pdf_path):
            print(f"[{index}/{len(plt_files)}] ⏭️ Skipping {filename} (PDF already exists)")
                            
            continue
            
        print(f"[{index}/{len(plt_files)}] ⚙️ Converting: {filename}")
        
        try:
            # 1. Open Creo View
            subprocess.Popen([CREO_VIEW_PATH, file_path])
            time.sleep(1.8) # Wait for it to open and render

            # 2. Grab the window
            windows = [w for w in gw.getAllWindows() if 'Creo View' in w.title]
            if not windows:
                print(f"   ❌ Creo View window not found for {filename}.")
                os.system("taskkill /f /im pvexpress.exe >nul 2>&1")
                continue
                
            creo_win = windows[0]
            creo_win.activate()
            time.sleep(0.5) 
            
            # Click center to focus
            center_x = creo_win.left + (creo_win.width // 2)
            center_y = creo_win.top + (creo_win.height // 2)
            pyautogui.click(center_x, center_y)
            time.sleep(0.5)

            # 3. Print to PDF
            pyautogui.hotkey('ctrl', 'p')
            time.sleep(0.5) 
            
            # Tab to OK button
            pyautogui.press('tab', presses=9, interval=0.1) 
            time.sleep(0.5) 
            pyautogui.press('enter')
            
            # 4. Save Dialog
            time.sleep(0.5) 
            pyautogui.write(output_pdf_path)


            time.sleep(0.5)
            pyautogui.press('enter')
            
            # Wait for PDF to generate
            time.sleep(0.5) 
            
            # 5. Auto-Kill Creo to free memory
            os.system("taskkill /f /im pvexpress.exe >nul 2>&1")
            
            # 6. Verify and Cleanup
            if os.path.exists(output_pdf_path):
                print(f"   ✅ Success! Created {base_name}.pdf")
                # Optional: Delete the original .plt to keep the folder clean
            else:
                #C:"\Users\gabriel.mejia-rivas\Documents\Pipeline\Drawings_To_Process\"
                
                print(f"   ❌ Failed to create PDF for {filename}")

        except Exception as e:
            print(f"   ❌ Automation crashed on {filename}: {e}")
            os.system("taskkill /f /im pvexpress.exe >nul 2>&1")

    print("\n🎉 BATCH CONVERSION COMPLETE!")
    print("You may now use your computer normally.")

if __name__ == "__main__":
    batch_convert_plts(LOCAL_PIPELINE_PATH)