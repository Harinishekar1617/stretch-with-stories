# Stretch With Stories — Story Yoga App

A web app that turns any YouTube children's story into a ready-to-use yoga class document.

## How it works
1. Paste a YouTube story URL
2. The app fetches the transcript, extracts keywords with Claude AI, and maps 30 yoga poses to the story sequence
3. Download a formatted Word document ready for your yoga class

---

## Deploy to Streamlit Cloud (free, 10 minutes)

### Step 1: Push code to GitHub
1. Create a free account at [github.com](https://github.com) if you don't have one
2. Create a new **public** repository (e.g. `stretch-with-stories`)
3. Upload these files to it:
   - `app.py`
   - `requirements.txt`
   - `README.md`

   You can drag-and-drop them in the GitHub web interface.

### Step 2: Deploy on Streamlit Cloud
1. Go to [share.streamlit.io](https://share.streamlit.io) and sign in with GitHub
2. Click **"New app"**
3. Select your repository, branch (`main`), and set the main file path to `app.py`
4. Click **"Deploy!"**

That's it — you'll get a public URL like `https://yourname-stretch-with-stories.streamlit.app`

### Step 3: Get your Anthropic API key
1. Go to [console.anthropic.com](https://console.anthropic.com)
2. Sign up with your **personal** email (not PayPal)
3. Go to **API Keys** → **Create Key**
4. Copy the key — you'll paste it in the app sidebar each time you use it

> **Cost:** Claude Haiku costs ~$0.001 per story (fractions of a cent). A $5 credit lasts thousands of stories.

---

## Run locally (alternative)

```bash
pip install -r requirements.txt
streamlit run app.py
```

Then open http://localhost:8501 in your browser.

---

## Workflow
```
YouTube URL
    → transcript (youtube-transcript-api)
    → keywords + summary (Claude)
    → 30 yoga poses mapped to story sequence (Claude)
    → downloadable .docx
```
