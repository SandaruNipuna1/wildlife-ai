from pathlib import Path
import streamlit as st
from PIL import Image

from wildlife_ai.catalog import SPECIES, search_species, get_species
from wildlife_ai.classifier import DEFAULT_CHECKPOINT, predict_species

st.set_page_config(
    page_title="Wildlife AI | Intelligent Wildlife Explorer",
    page_icon="🐾",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
    .block-container {padding-top: 2rem; padding-bottom: 3rem;}
    .hero {
        padding: 2.2rem 2.4rem;
        border-radius: 1.2rem;
        background: linear-gradient(120deg, #102b25 0%, #1d4938 55%, #426a48 100%);
        color: #f4f7ef;
        margin-bottom: 1.5rem;
    }
    .hero h1 {font-size: 2.7rem; margin-bottom: .25rem; color: #f4f7ef;}
    .hero p {font-size: 1.05rem; opacity: .9; margin-bottom: 0;}
    .muted {color: #718078; font-size: .9rem;}
    div[data-testid="stMetric"] {
        background: rgba(128, 155, 128, .10);
        border: 1px solid rgba(128, 155, 128, .22);
        padding: 1rem;
        border-radius: .8rem;
    }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 🐾 Wildlife AI")
    st.caption("Explore the natural world with AI")
    page = st.radio(
        "Navigation",
        ["Home", "Identify species", "Wildlife explorer", "About"],
        label_visibility="collapsed",
    )
    st.divider()
    st.caption("GLOBAL WILDLIFE · COMPUTER VISION · CONSERVATION")

if page == "Home":
    st.markdown("""
    <div class="hero">
        <h1>Wildlife AI</h1>
        <p>An intelligent wildlife explorer. Discover species, understand habitats,
        and explore the extraordinary diversity of life on Earth.</p>
    </div>
    """, unsafe_allow_html=True)

    st.subheader("Explore the wild")
    c1, c2, c3 = st.columns(3)
    c1.metric("Species in starter catalogue", len(SPECIES))
    c2.metric("Explorer", "Available")
    model_available = DEFAULT_CHECKPOINT.is_file()
    c3.metric("Image classifier", "Available" if model_available else "Not installed")

    st.markdown("### Start exploring")
    left, middle, right = st.columns(3)
    with left:
        st.markdown("#### 📷 Identify wildlife")
        st.write("Upload an animal photograph and explore the image-classification workflow.")
    with middle:
        st.markdown("#### 🌎 Discover species")
        st.write("Search common names, scientific names, diets, and natural habitats.")
    with right:
        st.markdown("#### 🌱 Understand conservation")
        st.write("Learn why species information and conservation context matter.")

    if model_available:
        st.success("A trained 30-species EfficientNet-B0 checkpoint is available in this environment. Predictions are experimental and limited to its training classes.")
    else:
        st.info("The trained model checkpoint is not installed in this environment. You can still explore the wildlife catalogue; image identification becomes available after training or adding the checkpoint.")

elif page == "Identify species":
    st.title("📷 Identify an animal")
    st.write("Upload a clear image. The current model recognizes only its 30 training classes.")
    uploaded = st.file_uploader("Choose an image", type=["jpg", "jpeg", "png", "webp"])

    if uploaded:
        try:
            image = Image.open(uploaded).convert("RGB")
            st.image(image, caption="Uploaded wildlife image", width="stretch")
            if st.button("Analyze image", type="primary"):
                with st.spinner("Analyzing image..."):
                    prediction = predict_species(image)

                if prediction["mode"] == "uncertain":
                    st.warning("Uncertain result — this image may show an animal outside the model's supported classes.")
                    st.subheader("No reliable identification")
                    st.metric("Highest model score", f'{prediction["confidence"]:.1%}')
                    st.write(prediction["note"])
                    st.markdown("**Closest matches (not confirmed identifications)**")
                    for item in prediction["top_predictions"]:
                        st.write(f"- {item['label']}: {item['confidence']:.1%}")
                elif prediction["mode"] == "unavailable":
                    st.error(prediction["note"])
                else:
                    st.success("Prediction from the trained model")
                    st.subheader(prediction["label"])
                    st.metric("Model confidence score", f'{prediction["confidence"]:.1%}')
                    st.write(prediction["note"])
                    details = get_species(prediction["label"])
                    if details:
                        st.markdown(f"**Scientific name:** *{details['scientific_name']}*")
                        st.write(details["description"])
                    st.markdown("**Other model matches**")
                    for item in prediction["top_predictions"][1:]:
                        st.write(f"- {item['label']}: {item['confidence']:.1%}")
        except Exception as exc:
            st.error(f"Could not read or analyze this image: {exc}")
    else:
        st.caption("Supported formats: JPG, JPEG, PNG, WEBP.")

elif page == "Wildlife explorer":
    st.title("🌎 Wildlife knowledge explorer")
    st.write("Search the starter catalogue. The catalogue will expand with sourced records as the project develops.")
    query = st.text_input("Search species", placeholder="Try elephant, Panthera, or forest")
    results = search_species(query)
    st.caption(f"{len(results)} species found")
    if not results:
        st.info("No species match that search yet.")
    for animal in results:
        with st.expander(f"{animal['common_name']} · {animal['scientific_name']}"):
            st.write(animal["description"])
            a, b = st.columns(2)
            a.write(f"**Habitat**\n\n{animal['habitat']}")
            b.write(f"**Diet**\n\n{animal['diet']}")
            st.write(f"**Conservation status:** {animal['status']}")
            st.caption("Starter data only. Conservation assessments should be verified against current authoritative records before relying on them.")

else:
    st.title("About Wildlife AI")
    st.write(
        "Wildlife AI is an educational data science and computer vision project. "
        "Its goal is to make wildlife exploration approachable while demonstrating "
        "responsible machine learning development."
    )
    st.markdown("### Planned capabilities")
    st.markdown("""
    - Image-based animal species classification
    - Searchable wildlife knowledge catalogue
    - Habitat and geographic exploration
    - Conservation data with source attribution and update dates
    - Multi-animal object detection
    - Optional natural-language wildlife assistant
    """)
    st.markdown("### Responsible use")
    st.warning(
        "Model outputs can be wrong. Do not use this application as the sole basis "
        "for wildlife management, conservation decisions, or handling an animal. "
        "Avoid publishing precise locations of threatened wildlife."
    )
    st.markdown("### Technology")
    st.write("Python · Streamlit · PyTorch · Computer Vision · Data Science")
