# Legacy Drawing Digitizer: AS400 to AI Pipeline

## The Problem
As a design engineer, having an accurate, searchable hardware database is critical. My company's source of truth is an IBM legacy database, which attempted to track hardware (like screws and capscrews) using "extended descriptions" assigned to new part numbers. 

Because there was no rigid standard or data-entry process in place, the AS400 database became polluted with unstructured, inconsistent, and often garbage information. It was functionally useless for engineering design work.

## The First Attempt (CAD Extraction)
I initially built a script to extract metadata directly from our Creo 3D models (which I will be uploading to a separate repository). However, I quickly hit a wall: not all parts from the AS400 system have corresponding 3D models in Creo. Since AS400 is the ultimate source of truth, relying solely on CAD data meant the database would always be incomplete.

## The Final Solution
The only logical path forward was to go straight to the source: **scanning every single legacy engineering drawing.** This project is an automated AI Vision pipeline that crawls a shared network drive, filters out invalid or prototype folders, finds the latest revision of tabulated drawings, and uses a local Large Vision Model (Qwen 3.5 VL via Ollama Cloud) to read the actual pixels of the drawings. It extracts precise dimensional data (Thread Size, Length, Material, Finish) and merges it back into a clean, standardized Excel database.

## Architecture & Features
* **Nuclear Folder Filtering:** A Python `os.walk` algorithm that aggressively prunes irrelevant network directories (like prototypes or tooling) before searching, saving massive amounts of compute time.
* **Smart Revision Scoring:** Automatically parses filenames to ensure only the highest and most recent revision of a drawing is downloaded.
* **Lossless Image Pipeline:** Bypasses traditional, flawed PDF text-layer extraction (pdfplumber) by converting drawings to lossless PNGs/JPEGs using PyMuPDF and OpenCV, ensuring the AI reads the true visual data.
* **AI Vision Extraction:** Uses a 235-billion parameter multimodal AI to read complex, charted engineering matrices and output strict, nested JSON arrays.
* **Hash Checkpointing:** Real-time state saving (`master_hash.json`) allows the pipeline to be paused and resumed without losing progress or spending redundant API calls.

## Tech Stack
* Python (Pandas, OpenCV, PyMuPDF)
* Ollama Cloud (Qwen3.5-VL:235B)
* JSON & Base64 encoding
