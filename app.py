import streamlit as st
from docx import Document
from PIL import Image, ImageDraw, ImageFont
import io
import math
from pathlib import Path

# Page configuration
st.set_page_config(
    page_title="Text to Image Encoder",
    page_icon="🖼️",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
    <style>
    .main {
        padding: 2rem;
    }
    .stTitle {
        color: #FF6B6B;
        font-size: 2.5rem;
    }
    .stSubheader {
        color: #4ECDC4;
    }
    </style>
""", unsafe_allow_html=True)

# Function to extract text from a DOCX file
def extract_text_from_docx(file):
    """Extract text from DOCX file"""
    try:
        doc = Document(file)
        text = "\n".join([paragraph.text for paragraph in doc.paragraphs])
        return text
    except Exception as e:
        st.error(f"Error reading DOCX file: {e}")
        return None

# Function to extract text from TXT file
def extract_text_from_txt(file):
    """Extract text from TXT file"""
    try:
        text = file.read().decode("utf-8")
        return text
    except Exception as e:
        st.error(f"Error reading TXT file: {e}")
        return None

from codec import text_to_binary, binary_to_image, decode_image

# Streamlit UI
st.title("🖼️ Text to Image Encoder")

st.markdown("""
    ### Transform Your Words Into Art
    Save your precious words as unique pixelated images. Upload a document and watch it transform into visual data!
""")

# Create two columns
col1, col2 = st.columns([1, 1])

with col1:
    st.subheader("📤 Upload & Convert")
    
    # Tab selection
    tab1, tab2 = st.tabs(["Text to Image", "Image to Text"])
    
    with tab1:
        # File uploader
        uploaded_file = st.file_uploader("Choose a file", type=["docx", "txt"])
        
        if uploaded_file is not None:
            # Extract text based on file type
            if uploaded_file.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
                text = extract_text_from_docx(uploaded_file)
            else:
                text = extract_text_from_txt(uploaded_file)
            
            if text:
                st.success(f"✅ Extracted {len(text)} characters")
                
                # Display extracted text (limited)
                with st.expander("👀 View Extracted Text"):
                    st.text_area("Extracted Text:", value=text[:500] + "..." if len(text) > 500 else text, height=150, disabled=True)
    
    with tab2:
        st.write("Upload an encoded image to decode it back to text")
        image_file = st.file_uploader("Choose an image", type=["png"])
        if image_file is not None:
            st.caption("Match the original colors and pixel size, then read the result below.")

with col2:
    st.subheader("🎨 Customize Colors")
    
    # Color pickers in sidebar for better UX
    col_a, col_b = st.columns(2)
    
    with col_a:
        color_1 = st.color_picker("Color for '1' bits", "#FFA500", key="color1")  # Orange
    
    with col_b:
        color_0 = st.color_picker("Color for '0' bits", "#00008B", key="color2")  # Dark Blue
    
    st.subheader("⚙️ Image Settings")
    
    bit_size = st.slider("Pixel Size (bit_size)", min_value=1, max_value=10, value=2, 
                        help="Size of each bit in pixels. Larger = bigger image")

if color_1 == color_0:
    st.error("Choose two different colors.")
    st.stop()
if image_file is not None:
    from PIL import ImageColor
    try:
        with Image.open(image_file, formats=["PNG"]) as source:
            decoded = decode_image(source, bit_size, ImageColor.getrgb(color_1), ImageColor.getrgb(color_0))
        st.text_area("Decoded text", decoded, height=180, disabled=True)
        st.download_button("Download decoded text", decoded, "decoded.txt")
    except (OSError, ValueError, Image.DecompressionBombError):
        st.error("Use an original PNG with matching colors and pixel size.")

# Main conversion area
if uploaded_file is not None and text:
    st.divider()
    st.subheader("🔄 Conversion Process")
    
    # Create three columns for stats
    stat_col1, stat_col2, stat_col3 = st.columns(3)
    
    # Convert text to binary
    if "\0" in text or len(text.encode("utf-8")) > 131072:
        st.error("Use at most 128 KiB of UTF-8 text without NUL characters.")
        st.stop()
    binary_equivalent = text_to_binary(text)
    
    with stat_col1:
        st.metric("Characters", len(text))
    
    with stat_col2:
        st.metric("Binary Bits", len(binary_equivalent))
    
    with stat_col3:
        image_dimension = math.ceil(len(binary_equivalent) ** 0.5) * bit_size
        st.metric("Image Size", f"{image_dimension}×{image_dimension}")
    
    if image_dimension > 4096:
        st.error("Reduce pixel size or text length.")
        st.stop()

    # Convert hex color to RGB tuple
    color_1_rgb = tuple(int(color_1[i:i+2], 16) for i in (1, 3, 5))
    color_0_rgb = tuple(int(color_0[i:i+2], 16) for i in (1, 3, 5))

    # Convert binary to image with custom colors
    with st.spinner("🎨 Generating image..."):
        image = binary_to_image(binary_equivalent, bit_size=bit_size, color_1=color_1_rgb, color_0=color_0_rgb)
    
    st.divider()
    st.subheader("✨ Generated Image")
    
    # Display the image
    col_image1, col_image2 = st.columns([2, 1])
    
    with col_image1:
        st.image(image, caption="Your Pixelated Data Art", use_column_width=True)
    
    with col_image2:
        st.info("""
        **Image Details:**
        - Format: PNG
        - Each pixel represents a bit
        - Keep the selected colors and pixel size for decoding
        - UTF-8 text with zero padding
        """)
    
    st.divider()
    st.subheader("💾 Download & Share")
    
    # Save image to bytes
    img_bytes = io.BytesIO()
    image.save(img_bytes, format='PNG')
    img_bytes.seek(0)
    
    col_download1, col_download2 = st.columns(2)
    
    with col_download1:
        st.download_button(
            label="📥 Download as PNG",
            data=img_bytes,
            file_name=f"encoded_{Path(uploaded_file.name).stem}.png",
            mime="image/png",
            use_container_width=True
        )
    
    with col_download2:
        # Save binary to text file
        binary_bytes = io.BytesIO(binary_equivalent.encode())
        st.download_button(
            label="📄 Download Binary Code",
            data=binary_bytes,
            file_name=f"binary_{Path(uploaded_file.name).stem}.txt",
            mime="text/plain",
            use_container_width=True
        )

# Footer
st.divider()
col_footer1, col_footer2, col_footer3 = st.columns(3)

with col_footer1:
    st.markdown("### 👤 Creator")
    st.write("**Ishank Mishra**")

with col_footer2:
    st.markdown("### 📧 Contact")
    st.write("[GitHub](https://github.com/Ishank2301)")

with col_footer3:
    st.markdown("### 🤝 Collaborate")
    st.write("Open for group projects and collaboration!")