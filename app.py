import streamlit as st
import anthropic
import json
import re
import io
from youtube_transcript_api import YouTubeTranscriptApi
from docx import Document
from docx.shared import Pt, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH

# ── Unified LLM call (works with both Anthropic and PayPal/OpenAI) ─────────────
def llm_call(prompt: str, provider: str, api_key: str, model: str) -> str:
    if provider == "Anthropic":
        client = anthropic.Anthropic(api_key=api_key)
        response = client.messages.create(
            model=model, max_tokens=8192,
            messages=[{"role": "user", "content": prompt}]
        )
        return response.content[0].text
    else:  # PayPal / OpenAI-compatible
        from langchain_openai import ChatOpenAI
        from langchain_core.messages import HumanMessage
        chat = ChatOpenAI(
            base_url="https://aiplatform.dev51.cbf.dev.paypalinc.com/cosmosai/llm/v1",
            api_key=api_key,
            model="gpt-4o",
            temperature=0.0,
        )
        response = chat.invoke([HumanMessage(content=prompt)])
        return response.content

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(page_title="Stretch With Stories", page_icon="🧘", layout="centered")
st.title("🧘 Stretch With Stories")
st.caption("Paste a YouTube story URL → get a ready-to-use yoga class document")

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.header("⚙️ Settings")

    provider = st.radio("AI Provider", ["Anthropic (Claude)", "PayPal API (test only)"],
                        help="Use PayPal to test, switch to Anthropic before deploying")

    if provider == "Anthropic (Claude)":
        api_key = st.text_input("Anthropic API Key", type="password",
                                help="Get yours at https://console.anthropic.com",
                                placeholder="sk-ant-...")
        model_choice = st.selectbox("Model",
                                    ["claude-haiku-4-5-20251001", "claude-sonnet-4-6"],
                                    help="Haiku is faster & cheaper; Sonnet is more detailed")
        provider_key = "Anthropic"
        st.markdown("---")
        st.markdown("**Get an API key:**\n1. [console.anthropic.com](https://console.anthropic.com)\n2. Sign up → API Keys → Create Key")
    else:
        api_key = st.text_input("PayPal CosmosAI API Key", type="password",
                                placeholder="Paste your PayPal API key...")
        st.warning("⚠️ Test mode — PayPal API only works on PayPal network. Switch to Anthropic before deploying.")
        model_choice = "gpt-4o"
        provider_key = "PayPal"

# ── Helpers ───────────────────────────────────────────────────────────────────

def extract_video_id(url: str) -> str | None:
    for p in [r"(?:v=|\/)([0-9A-Za-z_-]{11}).*", r"(?:youtu\.be\/)([0-9A-Za-z_-]{11})"]:
        m = re.search(p, url)
        if m:
            return m.group(1)
    return None


def get_transcript(video_id: str) -> str:
    transcript = YouTubeTranscriptApi.get_transcript(video_id)
    return " ".join(t["text"] for t in transcript)


def extract_keywords_and_summary(transcript: str, client, model: str, provider: str = "Anthropic") -> dict:
    prompt = f"""Analyze this children's story transcript. Return ONLY a valid JSON object, no markdown, no preamble.

JSON structure:
{{
    "title": "story title",
    "summary": "2-3 sentence summary of the story",
    "transcript": "full transcript with proper punctuation and complete sentences",
    "keywords": ["keyword1", "keyword2", ...]
}}

CRITICAL RULES FOR KEYWORDS:
- Extract exactly 30 keywords in the ORDER they first appear in the story
- ONLY concrete, physical nouns: animals, characters, objects, places, foods, tools, body parts, nature items
- Good examples: wolf, goat, scissors, white feet, clock case, bread, needle, thread, well, meadow, beanstalk, golden egg, harp, hen, cow, pig, tree, door, table, chair, curtains
- BAD — do NOT include abstract words: fear, courage, deception, harmony, danger, cunning, happiness, relief
- Each keyword must be something a child can physically act out or see as a shape with their body
- Prefer specific story nouns (e.g. "beanstalk" not "plant", "clock case" not "furniture")

Story transcript:
{transcript}"""

    raw = llm_call(prompt, provider, client, model).strip()
    raw = re.sub(r"^```json\s*", "", raw)
    raw = re.sub(r"```$", "", raw).strip()
    return json.loads(raw)


def generate_story_with_poses(transcript: str, info: dict, client, model: str, provider: str = "Anthropic") -> str:
    keywords_str = ", ".join(info.get("keywords", []))
    summary = info.get("summary", "")
    clean_transcript = info.get("transcript", transcript)

    prompt = f"""You are a children's yoga teacher. Rewrite the story below with yoga poses embedded inline — exactly like the examples.

Story summary: {summary}
Keywords (in story order): {keywords_str}

Full transcript:
{clean_transcript}

YOUR TASK:
Rewrite the story as flowing paragraphs. Every time a keyword appears, add the yoga pose immediately after it in parentheses.

FORMAT RULES (follow exactly):
- Poses go in parentheses directly after the keyword: "The wolf (Downward Dog) crept closer..."
- For simple poses just write the pose name: (Tree Pose) or (Child Pose)
- For poses needing a cue, add a colon and brief instruction: (Chair Pose: sit back as if in a chair)
- Keep the story text natural and readable — do not interrupt the flow
- Use child-friendly pose names kids aged 5-10 can understand and act out

POSE SELECTION RULES:
- The pose shape must physically resemble the keyword
  - Animal → pose named after that animal, or a pose that looks like it (wolf → Downward Dog on all fours)
  - Tall object (tree, beanstalk) → Tree Pose or Mountain Pose, standing tall
  - Small/hiding object (clock case, egg, seed) → Child Pose or Garland Pose, curled small
  - Sharp/narrow object (needle, knife) → Half Moon or Warrior III, one sharp line
  - Wide object (scissors, door, gate) → Warrior II or Star Pose, arms and legs wide
  - Round/heavy object (pot, stone, egg) → Boat Pose or Bridge Pose
  - Flying/bird → Eagle Pose or Warrior III arms wide
- Avoid poses that need explanation about emotions — the shape should speak for itself

EXAMPLES from real Stretch With Stories documents:

Example 1 (squash and a squeeze):
Once, there was an old lady who lived by herself in a very small house (House Pose). She had a table and chairs (Chair Pose) and a jug on the shelf (Table Pose). The wise old man said "Take in your hen" (Hen/Garland Pose). She took the hen in — the hen laid an egg (Egg/Child Pose) and flapped round the room (Bird Pose). Then "Take in your cow" said the wise man (Cow Pose: on all fours, round your back up and then down). The cow jumped on the table and started dancing (Dancer's Pose).

Example 2 (Chimpanzees of happy town):
There was a town where all the houses looked the same and they were grey (House Pose). Children were unhappy because there were no parks to play in (Child Pose). There were no trees at all (Tree Pose). Chutney came home with a box which had a seed inside (Treasure Chest Pose). He planted it (Seed Pose: knee hugging) and watered it (Hose Pose) and watched it slowly grow (rise from Garland to Tree Pose). "Chop it down!" shouted the mayor (Woodchopper Pose).

Now rewrite the full story in this style. Keep ALL the story content — do not shorten or summarise it."""

    return llm_call(prompt, provider, client, model)


def build_docx(title: str, story_with_poses: str, summary: str) -> bytes:
    doc = Document()

    # Title
    title_para = doc.add_heading(title, level=1)
    title_para.alignment = WD_ALIGN_PARAGRAPH.CENTER
    doc.add_paragraph()

    # Summary line at top (matching existing docs)
    p = doc.add_paragraph()
    run = p.add_run("Summary: ")
    run.bold = True
    p.add_run(summary)
    doc.add_paragraph()

    # Story with inline poses — render (pose cues) in a different colour so they stand out
    for para_text in story_with_poses.split("\n"):
        para_text = para_text.strip()
        if not para_text:
            doc.add_paragraph()
            continue

        p = doc.add_paragraph()
        # Split on parenthetical pose cues e.g. (Tree Pose) or (Chair Pose: sit back)
        parts = re.split(r"(\([^)]+\))", para_text)
        for part in parts:
            if re.match(r"^\([^)]+\)$", part):
                # This is a pose cue — bold and blue
                run = p.add_run(part)
                run.bold = True
                run.font.color.rgb = RGBColor(0x1F, 0x69, 0xC0)  # blue
            else:
                p.add_run(part)

    buf = io.BytesIO()
    doc.save(buf)
    buf.seek(0)
    return buf.read()


# ── Main UI ───────────────────────────────────────────────────────────────────

youtube_url = st.text_input("YouTube story URL", placeholder="https://www.youtube.com/watch?v=...")
generate_btn = st.button("✨ Generate Story Yoga Class", type="primary", use_container_width=True)

if generate_btn:
    if not api_key:
        st.error("Please enter your Anthropic API key in the sidebar.")
        st.stop()
    if not youtube_url:
        st.error("Please enter a YouTube URL.")
        st.stop()

    video_id = extract_video_id(youtube_url)
    if not video_id:
        st.error("Could not extract a video ID from that URL. Please check it.")
        st.stop()

    with st.status("Processing...", expanded=True) as status:
        st.write("📥 Fetching YouTube transcript...")
        try:
            transcript = get_transcript(video_id)
        except Exception as e:
            st.error(f"Could not fetch transcript: {e}\n\nMake sure the video has captions enabled.")
            st.stop()
        st.write(f"✅ Transcript fetched ({len(transcript.split())} words)")

        st.write("🔍 Extracting keywords & summary...")
        try:
            info = extract_keywords_and_summary(transcript, api_key, model_choice, provider_key)
        except Exception as e:
            st.error(f"Keyword extraction failed: {e}")
            st.stop()

        title = info.get("title", "Story Yoga Class")
        st.write(f"✅ Keywords extracted — **{title}**")

        st.write("🧘 Weaving yoga poses into the story...")
        try:
            story_with_poses = generate_story_with_poses(transcript, info, api_key, model_choice, provider_key)
        except Exception as e:
            st.error(f"Story generation failed: {e}")
            st.stop()

        st.write("📄 Building Word document...")
        docx_bytes = build_docx(title, story_with_poses, info.get("summary", ""))
        status.update(label="✅ Done!", state="complete")

    st.success(f"**{title}** is ready!")

    st.download_button(
        label="⬇️ Download Word Document",
        data=docx_bytes,
        file_name=f"{title.replace(' ', '_')}.docx",
        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        use_container_width=True,
    )

    with st.expander("📖 Preview"):
        st.markdown(story_with_poses)

    with st.expander("🔑 Keywords extracted"):
        st.write(", ".join(info.get("keywords", [])))
