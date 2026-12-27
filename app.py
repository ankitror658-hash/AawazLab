import os
from pathlib import Path
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, Response
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

BASE_DIR = Path(__file__).parent
STATIC_DIR = BASE_DIR / "static"
INDEX_FILE = STATIC_DIR / "index.html" if (STATIC_DIR / "index.html").exists() else BASE_DIR / "index.html"

app = FastAPI(title="AawazLab API", version="1.2.0")
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

VOICES = [
    {"id": "Charon", "name": "Charon", "category": "Narrator", "tone": "Deep & Informative", "gender": "Male"},
    {"id": "Aoede", "name": "Aoede", "category": "Podcast", "tone": "Warm & Breezy", "gender": "Female"},
    {"id": "Kore", "name": "Kore", "category": "News", "tone": "Firm & Clear", "gender": "Female"},
    {"id": "Puck", "name": "Puck", "category": "Energetic", "tone": "Upbeat & Lively", "gender": "Male"},
    {"id": "Zephyr", "name": "Zephyr", "category": "Teacher", "tone": "Bright & Friendly", "gender": "Female"},
    {"id": "Fenrir", "name": "Fenrir", "category": "Trailer", "tone": "Excitable & Bold", "gender": "Male"},
    {"id": "Leda", "name": "Leda", "category": "Storyteller", "tone": "Youthful & Soft", "gender": "Female"},
    {"id": "Orus", "name": "Orus", "category": "Documentary", "tone": "Strong & Steady", "gender": "Male"},
    {"id": "Despina", "name": "Despina", "category": "Calm", "tone": "Smooth & Gentle", "gender": "Female"},
    {"id": "Umbriel", "name": "Umbriel", "category": "Tech AI", "tone": "Easy-going & Clear", "gender": "Male"},
    {"id": "Callirrhoe", "name": "Callirrhoe", "category": "Conversational", "tone": "Easy-going & Friendly", "gender": "Female"},
    {"id": "Autonoe", "name": "Autonoe", "category": "Reels / Shorts", "tone": "Bright & Cheerful", "gender": "Female"},
    {"id": "Enceladus", "name": "Enceladus", "category": "Soft / ASMR", "tone": "Soft & Breathy", "gender": "Male"},
    {"id": "Iapetus", "name": "Iapetus", "category": "Explainer", "tone": "Clear & Clean", "gender": "Male"},
    {"id": "Algieba", "name": "Algieba", "category": "Radio / Ads", "tone": "Smooth & Flowing", "gender": "Male"},
    {"id": "Erinome", "name": "Erinome", "category": "Presenter", "tone": "Clear & Articulate", "gender": "Female"},
    {"id": "Algenib", "name": "Algenib", "category": "Horror / Character", "tone": "Gravelly & Deep", "gender": "Male"},
    {"id": "Rasalgethi", "name": "Rasalgethi", "category": "Educator", "tone": "Informative Narrator", "gender": "Male"},
    {"id": "Laomedeia", "name": "Laomedeia", "category": "Vlog / Promo", "tone": "Upbeat & Positive", "gender": "Female"},
    {"id": "Achernar", "name": "Achernar", "category": "Bedtime Story", "tone": "Soft & Warm", "gender": "Female"},
    {"id": "Alnilam", "name": "Alnilam", "category": "Authority", "tone": "Confident & Firm", "gender": "Male"},
    {"id": "Schedar", "name": "Schedar", "category": "Audiobook", "tone": "Even & Steady", "gender": "Male"},
    {"id": "Gacrux", "name": "Gacrux", "category": "Brand Story", "tone": "Mature & Steady", "gender": "Female"},
    {"id": "Pulcherrima", "name": "Pulcherrima", "category": "Call to Action", "tone": "Forward & Bold", "gender": "Male"},
    {"id": "Achird", "name": "Achird", "category": "Assistant", "tone": "Friendly & Kind", "gender": "Male"},
    {"id": "Zubenelgenubi", "name": "Zubenelgenubi", "category": "Casual Chat", "tone": "Casual & Relaxed", "gender": "Male"},
    {"id": "Vindemiatrix", "name": "Vindemiatrix", "category": "Meditation", "tone": "Gentle & Delicate", "gender": "Female"},
    {"id": "Sadachbia", "name": "Sadachbia", "category": "Gaming / Fun", "tone": "Lively & Vivid", "gender": "Male"},
    {"id": "Sadaltager", "name": "Sadaltager", "category": "Expert Guide", "tone": "Knowledgeable & Calm", "gender": "Male"},
    {"id": "Sulafat", "name": "Sulafat", "category": "Warm Host", "tone": "Warm & Approachable", "gender": "Female"},
]

VALID_VOICE_IDS = {v["id"] for v in VOICES}

VOICE_PRESETS = [
    {"id": "bunny", "label": "Bunny", "badge": "Cute", "voice": "Leda", "style": "cute cheerful playful cartoon bunny character, youthful sweet voice, expressive Hindi Hinglish fun", "sample": "Hii dosto! Main hoon Bunny, aur aaj hum milkar ek zabardast aur funny kahani sunenge!"},
    {"id": "bunty", "label": "Bunty", "badge": "Comedy", "voice": "Puck", "style": "cheeky funny energetic desi cartoon boy Bunty, lively comedy punchlines, animated Hindi Hinglish", "sample": "Oye suno yaar! Bunty ki entry ho gayi hai, ab dekho kaise poora game palatne wala hai!"},
    {"id": "horror", "label": "Horror Story", "badge": "Dark", "voice": "Algenib", "style": "scary slow suspenseful midnight storyteller", "sample": "Raat ke 2 baje jab poori haveli shant thi, tab upar wali seedhiyon se kisi ke chalne ki aawaz aayi."},
    {"id": "news", "label": "Hindi News", "badge": "Anchor", "voice": "Kore", "style": "crisp authoritative breaking news anchor", "sample": "Namaskar! Is waqt ki sabse badi khabar aa rahi hai jahan AI technology ne digital duniya badal di hai."},
    {"id": "shayari", "label": "Shayari / Sad", "badge": "Emotion", "voice": "Achernar", "style": "soft emotional poetic slow shayari", "sample": "Waqt badal gaya, log badal gaye, bas kuch yaadein thi jo aaj bhi wahi ruk gayi."},
    {"id": "motivation", "label": "Motivation", "badge": "Power", "voice": "Orus", "style": "deep powerful cinematic motivational coach", "sample": "Aaj ka dard kal ki taqat hai. Rukna mat, kyunki teri mehnat hi teri pehchan banegi."},
    {"id": "cricket", "label": "Cricket Hype", "badge": "Live", "voice": "Fenrir", "style": "excited stadium cricket commentary fast energy", "sample": "Aur ye zabardast shot! Gend hawa mein aur seedha boundary ke paar - six runs!"},
    {"id": "gaming", "label": "Gaming Intro", "badge": "Fun", "voice": "Sadachbia", "style": "hyper energetic gaming youtuber shoutcaster", "sample": "Yo guys! Aaj hum khelne wale hain sabse crazy survival challenge - video end tak zaroor dekhna!"},
    {"id": "trailer", "label": "Movie Trailer", "badge": "Epic", "voice": "Charon", "style": "epic deep movie trailer dramatic pause", "sample": "Ek shahar. Ek raaz. Aur sirf ek aakhiri mauka. Is season aa raha hai sabse bada dhamaka."},
    {"id": "tech", "label": "Tech Review", "badge": "Clear", "voice": "Umbriel", "style": "friendly modern tech reviewer clear pace", "sample": "Dosto, is naye phone ki battery aur camera testing humne ki - chaliye dekhte hain lena chahiye ya nahi."},
    {"id": "podcast", "label": "Podcast Host", "badge": "Warm", "voice": "Aoede", "style": "warm conversational podcast host natural", "sample": "Welcome back! Aaj ke episode mein hum baat karenge creators apna pehla online income kaise shuru karein."},
    {"id": "kids", "label": "Kids Story", "badge": "Cute", "voice": "Zephyr", "style": "bright cheerful playful children storyteller", "sample": "Ek tha chhota sa khargosh, jise chaand tak udne ka bahut bada sapna tha!"},
    {"id": "asmr", "label": "Calm / ASMR", "badge": "Soft", "voice": "Enceladus", "style": "gentle whispered soothing calm voice", "sample": "Gehri saans lo, aankhein band karo, aur saari chinta iss pal chhod do."},
    {"id": "ad", "label": "Radio / Promo", "badge": "Ads", "voice": "Algieba", "style": "smooth confident commercial promo announcer", "sample": "Ab apna professional voice-over banao sirf 10 second mein - try karo AawazLab bilkul free!"},
]



class TTSRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    voice: str = Field(default="Charon")
    style: str = Field(default="")
    model: str = Field(default="gemini-3.8-flash-lite-tts")


@app.get("/")
def serve_home():
    return FileResponse(INDEX_FILE)


@app.get("/api/voices")
def list_voices():
    return {"voices": VOICES}


@app.get("/api/presets")
def list_presets():
    return {"presets": VOICE_PRESETS}


@app.get("/api/health")
def health():
    return {
        "status": "ok",
        "api_key_configured": bool(os.getenv("GEMINI_API_KEY")),
        "voice_count": len(VOICES),
        "preset_count": len(VOICE_PRESETS),
        "max_chars": 5000,
    }


@app.post("/api/tts")
def generate_tts(payload: TTSRequest):
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        raise HTTPException(
            status_code=500,
            detail="GEMINI_API_KEY is not set on the server. Add it in Environment Variables / Secrets.",
        )

    voice_name = payload.voice if payload.voice in VALID_VOICE_IDS else "Charon"
    model_name = (
        payload.model
        if payload.model in {"gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts"}
        else "gemini-3.8-flash-lite-tts"
    )

    prompt_text = payload.text.strip()
    if payload.style.strip():
        prompt_text = f"Speak in a {payload.style.strip()} tone:\n{prompt_text}"

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model=model_name,
            contents=prompt_text,
            config=types.GenerateContentConfig(
                response_modalities=["AUDIO"],
                speech_config=types.SpeechConfig(
                    voice_config=types.VoiceConfig(
                        prebuilt_voice_config=types.PrebuiltVoiceConfig(
                            voice_name=voice_name
                        )
                    )
                ),
            ),
        )
        part = response.candidates[0].content.parts[0]
        audio_bytes = part.inline_data.data
        mime_type = getattr(part.inline_data, "mime_type", None) or "audio/wav"
        return Response(
            content=audio_bytes,
            media_type=mime_type,
            headers={"Content-Disposition": f'inline; filename="aawazlab_{voice_name.lower()}.wav"'},
        )
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"TTS generation failed: {exc}")
