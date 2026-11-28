"""Multilingual Voice Pipeline (English / Hindi / Marathi) — STT & TTS.
- TTS Tier 1: Google Cloud Chirp 3 HD Generative Voices (mr-IN-Chirp3-HD-Charon,
  hi-IN-Chirp3-HD-Charon, en-IN-Chirp3-HD-Charon) — studio-quality natural human Marathi/Hindi/Indian English.
- TTS Tier 2: Vertex AI Gemini 2.5 Flash Native TTS (gemini-2.5-flash-preview-tts, voice=Charon).
- TTS Tier 3: edge-tts Neural Indian Voices at natural speed (0% boost).
- STT: Google Cloud Speech-to-Text -> Vertex AI Gemini 3 Flash native multimodal audio transcription.
"""
from __future__ import annotations

import base64
import hashlib
import io
import os
import sys
import tempfile
import wave
from typing import Any

# In-memory TTS audio cache (instant <5ms playback for welcome messages & common answers)
_TTS_CACHE: dict[str, dict[str, Any]] = {}
_TTS_CACHE_MAX = 128

# Ensure edge-tts is importable if installed in scratch pylibs or venv
_EXTRA_PYLIBS = r"C:\Users\sachi\.gemini\antigravity\brain\3e5fc1b6-5f92-4b05-98df-5f94a62b54cd\scratch\pylibs"
if os.path.isdir(_EXTRA_PYLIBS) and _EXTRA_PYLIBS not in sys.path:
    sys.path.insert(0, _EXTRA_PYLIBS)

LANG_CODES = {
    "en": ("en-IN", "en-IN-Chirp3-HD-Charon", "en-IN-PrabhatNeural"),
    "hi": ("hi-IN", "hi-IN-Chirp3-HD-Charon", "hi-IN-MadhurNeural"),
    "mr": ("mr-IN", "mr-IN-Chirp3-HD-Charon", "mr-IN-ManoharNeural"),
}


def cloud_voice_available() -> bool:
    return bool(
        os.getenv("GOOGLE_APPLICATION_CREDENTIALS")
        or os.getenv("K_SERVICE")
        or os.getenv("USE_VERTEX_AI", "").lower() == "true"
        or os.getenv("VERTEX_PROJECT")
    )


def _pcm24k_to_wav_b64(pcm_bytes: bytes) -> str:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(24000)
        wf.writeframes(pcm_bytes)
    return base64.b64encode(buf.getvalue()).decode("ascii")


async def synthesize_speech_async(text: str, lang: str = "en") -> dict[str, Any]:
    lang_code, gcp_voice, edge_voice = LANG_CODES.get(lang, LANG_CODES["en"])
    clean_text = text.replace("*", "").replace("#", "").strip()[:1800]
    cache_key = hashlib.sha256(f"{lang}:{clean_text}".encode("utf-8")).hexdigest()
    if cache_key in _TTS_CACHE:
        hit = dict(_TTS_CACHE[cache_key])
        hit["cached"] = True
        return hit

    project = os.getenv("VERTEX_PROJECT", os.getenv("GOOGLE_CLOUD_PROJECT", "stable-ring-515218-r3")).strip()

    def _store_cache(payload: dict[str, Any]) -> dict[str, Any]:
        if len(_TTS_CACHE) >= _TTS_CACHE_MAX:
            _TTS_CACHE.pop(next(iter(_TTS_CACHE)))
        _TTS_CACHE[cache_key] = dict(payload)
        return payload

    # 1. Google Cloud Text-to-Speech — Chirp 3 HD (10% slower, crystal-clear human Marathi / Hindi / English)
    if cloud_voice_available():
        try:
            from google.api_core.client_options import ClientOptions
            from google.cloud import texttospeech

            opts = ClientOptions(quota_project_id=project) if project else None
            client = texttospeech.TextToSpeechClient(client_options=opts)
            synthesis_input = texttospeech.SynthesisInput(text=clean_text)
            voice = texttospeech.VoiceSelectionParams(language_code=lang_code, name=gcp_voice)
            audio_config = texttospeech.AudioConfig(
                audio_encoding=texttospeech.AudioEncoding.MP3,
                speaking_rate=0.90,
            )
            response = client.synthesize_speech(input=synthesis_input, voice=voice, audio_config=audio_config)
            return _store_cache({
                "provider": "google_cloud_chirp3_hd",
                "lang_code": lang_code,
                "voice_name": gcp_voice,
                "mime_type": "audio/mp3",
                "audio_base64": base64.b64encode(response.audio_content).decode("ascii"),
            })
        except Exception:
            pass

    # 2. Vertex AI Gemini 2.5 Flash Native TTS (calm, slightly slower pace)
    if cloud_voice_available() and project:
        try:
            from google import genai
            from google.genai import types

            client = genai.Client(vertexai=True, project=project, location="us-central1")
            lang_hint = {"mr": "pure native Marathi", "hi": "pure native Hindi", "en": "clear Indian English"}.get(lang, "clear Indian English")
            resp = client.models.generate_content(
                model="gemini-2.5-flash-preview-tts",
                contents=f"Speak the following aloud warmly, calmly, and about 10 percent slower than normal pace in {lang_hint}:\n{clean_text}",
                config=types.GenerateContentConfig(
                    response_modalities=["AUDIO"],
                    speech_config=types.SpeechConfig(
                        voice_config=types.VoiceConfig(
                            prebuilt_voice_config=types.PrebuiltVoiceConfig(voice_name="Charon")
                        )
                    ),
                ),
            )
            for part in resp.candidates[0].content.parts:
                if part.inline_data and part.inline_data.data:
                    raw = part.inline_data.data
                    mime = (part.inline_data.mime_type or "audio/pcm").lower()
                    if "pcm" in mime or "l16" in mime:
                        return _store_cache({
                            "provider": "vertex_gemini_2.5_tts",
                            "lang_code": lang_code,
                            "voice_name": "Charon",
                            "mime_type": "audio/wav",
                            "audio_base64": _pcm24k_to_wav_b64(raw),
                        })
                    return _store_cache({
                        "provider": "vertex_gemini_2.5_tts",
                        "lang_code": lang_code,
                        "voice_name": "Charon",
                        "mime_type": mime,
                        "audio_base64": base64.b64encode(raw).decode("ascii"),
                    })
        except Exception:
            pass

    # 3. High-quality Neural Indian TTS via edge-tts at -10% speed
    try:
        import edge_tts

        with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tf:
            tmp_mp3 = tf.name
        try:
            comm = edge_tts.Communicate(clean_text, edge_voice, rate="-10%")
            await comm.save(tmp_mp3)
            with open(tmp_mp3, "rb") as f:
                mp3_bytes = f.read()
            if mp3_bytes:
                return _store_cache({
                    "provider": "neural_indian_tts",
                    "lang_code": lang_code,
                    "voice_name": edge_voice,
                    "mime_type": "audio/mp3",
                    "audio_base64": base64.b64encode(mp3_bytes).decode("ascii"),
                })
        finally:
            if os.path.exists(tmp_mp3):
                try:
                    os.remove(tmp_mp3)
                except OSError:
                    pass
    except Exception:
        pass

    return {
        "provider": "browser_web_speech",
        "lang_code": lang_code,
        "mime_type": "audio/mp3",
        "audio_base64": None,
    }


def transcribe_audio(audio_bytes: bytes, lang: str = "en", mime_type: str = "audio/webm") -> dict[str, Any]:
    lang_code, _, _ = LANG_CODES.get(lang, LANG_CODES["en"])
    lang_label = {"en": "Indian English", "hi": "Hindi (Devanagari)", "mr": "Marathi (Devanagari)"}.get(lang, "English")

    # 1. Google Cloud Speech-to-Text when GCP credentials are present
    if cloud_voice_available():
        try:
            from google.cloud import speech

            client = speech.SpeechClient()
            audio = speech.RecognitionAudio(content=audio_bytes)
            config = speech.RecognitionConfig(
                encoding=speech.RecognitionConfig.AudioEncoding.WEBM_OPUS,
                language_code=lang_code,
                enable_automatic_punctuation=True,
            )
            response = client.recognize(config=config, audio=audio)
            transcript = " ".join(r.alternatives[0].transcript for r in response.results if r.alternatives).strip()
            if transcript:
                return {"provider": "google_cloud_stt", "lang_code": lang_code, "transcript": transcript}
        except Exception:
            pass

    # 2. Google Gemini 3 Flash native multimodal audio transcription (Vertex AI or API Key!)
    if audio_bytes:
        try:
            from google.genai import types
            from .agents import _get_genai_client

            client, provider_tag = _get_genai_client()
            if client:
                model_name = os.getenv("GEMINI_MODEL", "gemini-3-flash-preview")
                resp = client.models.generate_content(
                    model=model_name,
                    contents=[
                        types.Part.from_bytes(data=audio_bytes, mime_type=mime_type or "audio/webm"),
                        (
                            f"Transcribe this spoken cybersecurity question accurately in the EXACT language and script spoken by the user "
                            f"(preferred UI language hint: {lang_label}). If the speaker speaks Marathi, output pure Marathi Devanagari script. "
                            f"If the speaker speaks Hindi, output pure Hindi Devanagari script. If English, output English. "
                            f"Return ONLY the exact transcribed text with no quotes or commentary."
                        ),
                    ],
                )
                transcript = (resp.text or "").strip().strip('"').strip("'")
                if transcript:
                    return {"provider": f"{provider_tag}_stt ({model_name})", "lang_code": lang_code, "transcript": transcript}
        except Exception as exc:
            return {"provider": "error", "transcript": "", "note": f"Gemini STT failed: {exc.__class__.__name__}"}

    return {
        "provider": "browser_web_speech",
        "transcript": "",
        "note": "Configure GEMINI_API_KEY or use browser Web Speech recognition.",
    }
