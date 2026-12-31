from pathlib import Path

import streamlit as st
from PIL import Image, UnidentifiedImageError

from wildlife_ai.catalog import SPECIES, search_species, get_species
from wildlife_ai.classifier import DEFAULT_CHECKPOINT, get_model_classes, predict_species

st.set_page_config(
    page_title="Wildlife AI | Wildlife Explorer",
    page_icon="🐾",
    layout="wide",
    initial_sidebar_state="expanded",
)

ROOT = Path(__file__).resolve().parent
EXPERIMENT_02 = ROOT / "models" / "wildlife_efficientnet_b0_exp02.pth"
CHECKPOINT_OPTIONS = {
    "Experiment 02 (recommended)": EXPERIMENT_02,
    "Baseline": DEFAULT_CHECKPOINT,
}

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Playfair+Display:wght@600;700&display=swap');
:root { --forest: #163d32; --leaf: #dce9d8; }
.block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1440px; }
.hero { padding: 2.5rem 2.7rem; border-radius: 22px;
 background: radial-gradient(circle at 85% 20%, #527d59 0, transparent 35%),
 linear-gradient(120deg,#102b25,#24533e); color:#f5f7ef; margin-bottom:1.4rem; }
.hero h1 { font-family:'Playfair Display',serif; font-size:3rem; color:#f5f7ef; margin:0; }
.hero p { color:#e1eadf; font-size:1.08rem; max-width:760px; }
.eyebrow { letter-spacing:.16em; font-size:.72rem; font-weight:700; color:#c5ddbf; }
div[data-testid="stMetric"] { background:rgba(91,130,91,.08); border:1px solid rgba(91,130,91,.18); padding:1rem; border-radius:14px; }
div[data-testid="stExpander"] { border-radius:14px; }
section[data-testid="stSidebar"] { background:#f4f7f1; }
.small-note { color:#6a786e; font-size:.88rem; }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## 🐾 Wildlife AI")
    st.caption("A field guide powered by computer vision")
    pages = ["Home", "Identify wildlife", "Species explorer", "Model & methodology", "About"]
    requested_page = st.session_state.pop("page_override", "Home")
    page = st.radio(
        "Explore", pages, index=pages.index(requested_page) if requested_page in pages else 0,
        label_visibility="collapsed",
    )
    st.divider()
    st.markdown("**AI model**")
    available_options = {label: path for label, path in CHECKPOINT_OPTIONS.items() if path.is_file()}
    if available_options:
        selected_label = st.selectbox("Checkpoint", list(available_options))
        selected_checkpoint = available_options[selected_label]
    else:
        selected_checkpoint = DEFAULT_CHECKPOINT
        st.info("No trained checkpoint found in models/.")
    st.caption("Predictions are limited to the model's 30 trained classes.")

def hero(kicker: str, heading: str, description: str):
    st.markdown(
        f'<div class="hero"><div class="eyebrow">{kicker}</div><h1>{heading}</h1><p>{description}</p></div>',
        unsafe_allow_html=True,
    )

def render_species(animal: dict):
    st.markdown(f"### {animal['common_name']}")
    st.caption(animal["scientific_name"])
    st.write(animal["description"])
    left, right = st.columns(2)
    left.markdown(f"**Habitat**\n\n{animal['habitat']}")
    right.markdown(f"**Diet**\n\n{animal['diet']}")
    st.markdown(f"**Conservation status:** {animal['status']}")
    if animal.get("source"):
        st.caption(f"Source: {animal['source']}")

if page == "Home":
    hero("DISCOVER · IDENTIFY · PROTECT", "Explore the wild.", "Meet remarkable species, learn about the ecosystems they depend on, and experiment with AI-powered wildlife identification.")
    st.subheader("Your wildlife workspace")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Starter species", len(SPECIES))
    c2.metric("AI classes", "30")
    c3.metric("Training images", "1,500")
    c4.metric("Held-out accuracy", "82.9%")
    st.caption("Experiment 02 benchmark: 199 correct predictions from 240 held-out images. Results are preliminary and specific to this dataset.")
    st.divider()
    a, b = st.columns([1, 1], gap="large")
    with a:
        st.markdown("### 📷 Identify an animal")
        st.write("Upload a photograph and receive the model's top predictions with confidence scores and an uncertainty warning.")
        if st.button("Open species identification", type="primary", use_container_width=True):
            st.session_state["page_override"] = "Identify wildlife"
            st.rerun()
    with b:
        st.markdown("### 🌿 Explore the catalogue")
        st.write("Search a small starter collection by common name, scientific name, habitat or diet.")
        if st.button("Browse species", use_container_width=True):
            st.session_state["page_override"] = "Species explorer"
            st.rerun()
    st.info("This is an educational prototype. It does not identify every animal on Earth and is not a conservation decision tool.")

elif page == "Identify wildlife":
    hero("COMPUTER VISION", "What animal is this?", "Upload a clear wildlife photograph. The classifier returns its closest matches from the supported training classes.")
    uploaded = st.file_uploader("Choose an image", type=["jpg", "jpeg", "png", "webp"])
    if uploaded:
        try:
            image = Image.open(uploaded).convert("RGB")
            st.image(image, caption="Uploaded image", use_container_width=True)
            if st.button("Identify this animal", type="primary", use_container_width=True):
                with st.spinner("Examining the image…"):
                    prediction = predict_species(image, selected_checkpoint)
                if prediction["mode"] == "unavailable":
                    st.error(prediction["note"])
                else:
                    confidence = prediction["confidence"]
                    if prediction["mode"] == "uncertain":
                        st.warning("Uncertain identification. The image may show an unsupported species or be difficult to classify.")
                    else:
                        st.success("The model found a candidate within its supported classes.")
                    st.metric("Highest model score", f"{confidence:.1%}")
                    st.caption(prediction["note"])
                    st.markdown("#### Top model matches")
                    for rank, item in enumerate(prediction.get("top_predictions", []), start=1):
                        col1, col2 = st.columns([3, 1])
                        col1.write(f"**{rank}. {item['label']}**")
                        col2.write(f"{item['confidence']:.1%}")
                        st.progress(min(max(item["confidence"], 0.0), 1.0))
                    details = get_species(prediction.get("class_name", ""))
                    if details:
                        with st.expander("Species information"):
                            render_species(details)
                    st.caption("Scores are model outputs, not calibrated probabilities or proof of identity. Always verify important identifications independently.")
        except (UnidentifiedImageError, OSError, ValueError) as exc:
            st.error(f"That image could not be processed: {exc}")
    else:
        st.markdown("**Tips for better results**")
        st.write("- Use a sharp, well-lit image with the animal clearly visible.")
        st.write("- Keep the animal reasonably large in the frame.")
        st.write("- Avoid collages, screenshots and heavily obstructed subjects.")

elif page == "Species explorer":
    hero("WILDLIFE FIELD GUIDE", "Get to know the species.", "Search the starter catalogue and explore basic information about each animal.")
    query = st.text_input("Search species", placeholder="Try elephant, Panthera, forest or herbivore")
    filtered = search_species(query)
    groups = sorted({item.get("group", "Other") for item in filtered})
    chosen_group = st.selectbox("Animal group", ["All groups"] + groups)
    if chosen_group != "All groups":
        filtered = [item for item in filtered if item.get("group", "Other") == chosen_group]
    st.caption(f"Showing {len(filtered)} of {len(SPECIES)} catalogue records")
    if not filtered:
        st.info("No species matched. Try a broader search.")
    cols = st.columns(2)
    for index, animal in enumerate(filtered):
        with cols[index % 2]:
            with st.container(border=True):
                st.markdown(f"### {animal['common_name']}")
                st.caption(animal["scientific_name"])
                st.write(animal["description"])
                st.markdown(f"**Habitat:** {animal['habitat']}")
                st.markdown(f"**Diet:** {animal['diet']}")
                st.markdown(f"**Conservation status:** {animal['status']}")
                if animal.get("source"):
                    st.caption(f"Source: {animal['source']}")

elif page == "Model & methodology":
    hero("BEHIND THE PREDICTION", "How the AI works.", "A transparent overview of the current image-classification experiment.")
    st.markdown("### Model")
    st.write("EfficientNet-B0 with ImageNet transfer learning. Images are resized and center-cropped to 224 × 224 pixels, normalized with ImageNet statistics, and passed to a 30-class classifier.")
    st.markdown("### Dataset")
    st.write("The first experiment uses 1,500 iNaturalist photographs across 30 animal species, with 50 images per class. The split contains 1,050 training, 210 validation and 240 test images.")
    st.markdown("### Experiment results")
    st.table([
        {"Metric": "Test accuracy", "Experiment 01": "82.50%", "Experiment 02": "82.92%"},
        {"Metric": "Macro precision", "Experiment 01": "84.38%", "Experiment 02": "84.60%"},
        {"Metric": "Macro recall", "Experiment 01": "82.50%", "Experiment 02": "82.92%"},
        {"Metric": "Macro F1", "Experiment 01": "82.46%", "Experiment 02": "82.54%"},
        {"Metric": "Correct / test images", "Experiment 01": "198 / 240", "Experiment 02": "199 / 240"},
    ])
    st.warning("The improvement is only one additional correct test image. The test set has eight images per class, so per-class estimates are coarse. These scores should not be generalized to all wildlife photographs.")
    model_classes = get_model_classes(selected_checkpoint)
    with st.expander("View the model's trained classes"):
        if model_classes:
            st.caption(f"{len(model_classes)} classes stored in the selected checkpoint.")
            st.write(", ".join(name.replace("_", " ").replace("-", " ").title() for name in model_classes))
        else:
            st.info("A trained checkpoint is not available in this environment, so the class list cannot be loaded.")

    st.markdown("### Known limitations")
    st.markdown("- Closed-set classifier: it always chooses among the 30 known classes.")
    st.markdown("- Low-score warnings are a heuristic, not a validated unknown-species detector.")
    st.markdown("- Confidence scores are not calibrated probabilities.")
    st.markdown("- Similar-looking species, image backgrounds and photographer bias can affect results.")
    st.markdown("- The starter knowledge catalogue is smaller than the model's class list.")

else:
    hero("ABOUT THE PROJECT", "Technology for curiosity.", "Wildlife AI is an educational data science project combining computer vision with a searchable wildlife field guide.")
    st.markdown("### Technology stack")
    st.markdown("- Python and Streamlit for the application")
    st.markdown("- PyTorch and Torchvision for deep learning")
    st.markdown("- EfficientNet-B0 transfer learning")
    st.markdown("- iNaturalist Open Data photos with licence and attribution metadata")
    st.markdown("- Pytest and GitHub Actions for automated quality checks")
    st.markdown("### Responsible use")
    st.warning("Never use this prototype as the sole basis for wildlife management, conservation decisions, veterinary care or handling an animal. Do not publish precise locations of threatened wildlife. Verify facts and identifications with authoritative sources.")
    st.markdown("### Project repository")
    st.link_button("View Wildlife AI on GitHub", "https://github.com/SandaruNipuna1/wildlife-ai", use_container_width=True)
