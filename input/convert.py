import fitz  # PyMuPDF
import os

input_folder = "input"

if not os.path.exists(input_folder):
    print(f"Error: The folder '{input_folder}' was not found.")
else:
    for file_name in os.listdir(input_folder):
        full_path = os.path.join(input_folder, file_name)
        
        if file_name.lower().endswith(".pdf"):
            try:
                doc = fitz.open(full_path)
                page = doc.load_page(0) 
                pix = page.get_pixmap()
                
                output_name = full_path.replace(".pdf", ".png")
                pix.save(output_name)
                doc.close() # Close the file first!
                
                # --- NEW: Delete the PDF file ---
                os.remove(full_path) 
                print(f"Converted and deleted original: {file_name}")
                
            except Exception as e:
                print(f"Error processing {file_name}: {e}")