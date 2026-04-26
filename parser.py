import pdfplumber
import os


def extract_text(filepath):
    """Extract all text from a PDF using pdfplumber."""
    text = ""
    try:
        with pdfplumber.open(filepath) as pdf:
            for page in pdf.pages:
                extracted = page.extract_text()
                if extracted:
                    text += extracted + "\n"
    except Exception as e:
        print(f"Error reading PDF text: {e}")
    return text


def extract_profile_image(filepath, slug):
    """
    Try to extract the first embedded image from the PDF using PyMuPDF.
    Falls back to default avatar if fitz is blocked or no image found.
    """
    default = "/static/default_avatar.svg"
    try:
        import fitz  # PyMuPDF
        doc = fitz.open(filepath)
        for page in doc:
            image_list = page.get_images(full=True)
            if image_list:
                xref = image_list[0][0]
                base_image = doc.extract_image(xref)
                image_bytes = base_image["image"]
                ext = base_image.get("ext", "png")
                save_path = os.path.join("static", "uploads", f"{slug}.{ext}")
                with open(save_path, "wb") as f:
                    f.write(image_bytes)
                return f"/static/uploads/{slug}.{ext}"
    except Exception as e:
        print(f"Profile image extraction skipped: {e}")
    return default
