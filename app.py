import streamlit as st
import speech_recognition as sr
from googletrans import Translator, LANGUAGES
import subprocess
import tempfile

st.set_page_config(page_title="Universal Subtitle Generator", layout="wide")

st.title("🎬 Universal Subtitle Generator")
st.write("MP3 / Video / Text → Subtitles → Translate → Download")

recognizer = sr.Recognizer()
translator = Translator()

# --------------------------
# Language Setup
# --------------------------
speech_languages = {
    "Auto Detect": None,
    "English": "en-US",
    "Telugu": "te-IN",
    "Hindi": "hi-IN",
    "Tamil": "ta-IN",
    "Kannada": "kn-IN",
    "Malayalam": "ml-IN",
    "Spanish": "es-ES",
    "French": "fr-FR",
    "German": "de-DE",
    "Chinese": "zh-CN",
    "Japanese": "ja-JP"
}

translate_languages = {name.title(): code for code, name in LANGUAGES.items()}
translate_languages = {"None": None, **translate_languages}

# --------------------------
# Select Options
# --------------------------
file_type = st.radio("Choose Input Type", ["MP3 / WAV", "Video (MP4)", "Text File"])

input_lang = st.selectbox("Input Language", list(speech_languages.keys()))
output_lang = st.selectbox("Translate To", list(translate_languages.keys()))

# --------------------------
# Extract Audio
# --------------------------
def extract_audio(video_path, output_audio):
    command = [
        "ffmpeg",
        "-i", video_path,
        "-vn",
        "-acodec", "pcm_s16le",
        "-ar", "16000",
        "-ac", "1",
        output_audio,
        "-y"
    ]
    subprocess.run(command, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

# --------------------------
# Transcription
# --------------------------
def transcribe_audio(audio_path, lang_code):
    with sr.AudioFile(audio_path) as source:
        audio = recognizer.record(source)
    try:
        if lang_code:
            text = recognizer.recognize_google(audio, language=lang_code)
        else:
            text = recognizer.recognize_google(audio)
        return text
    except Exception as e:
        return f"Error: {e}"

# --------------------------
# Subtitle Generator
# --------------------------
def format_time(seconds):
    hrs = int(seconds // 3600)
    mins = int((seconds % 3600) // 60)
    secs = int(seconds % 60)
    return f"{hrs:02}:{mins:02}:{secs:02},000"

def generate_srt(text):
    words = text.split()
    chunk_size = 8
    srt = ""
    index = 1

    for i in range(0, len(words), chunk_size):
        chunk = " ".join(words[i:i + chunk_size])
        start_time = format_time(i)
        end_time = format_time(i + chunk_size)

        srt += f"{index}\n{start_time} --> {end_time}\n{chunk}\n\n"
        index += 1

    return srt

# --------------------------
# FILE HANDLING
# --------------------------
if file_type == "MP3 / WAV":
    uploaded_file = st.file_uploader("Upload Audio", type=["mp3", "wav"])

elif file_type == "Video (MP4)":
    uploaded_file = st.file_uploader("Upload Video", type=["mp4"])

else:
    uploaded_file = st.file_uploader("Upload Text File", type=["txt"])

# --------------------------
# PROCESS
# --------------------------
if uploaded_file:

    # TEXT FILE
    if file_type == "Text File":
        text = uploaded_file.read().decode("utf-8")

    else:
        with tempfile.NamedTemporaryFile(delete=False) as tmp:
            tmp.write(uploaded_file.read())
            file_path = tmp.name

        if file_type == "Video (MP4)":
            st.video(file_path)
            audio_path = file_path + ".wav"
            extract_audio(file_path, audio_path)
        else:
            st.audio(file_path)
            audio_path = file_path

        st.info("Transcribing...")
        text = transcribe_audio(audio_path, speech_languages[input_lang])

    if "Error" not in text:

        # Translation
        if translate_languages[output_lang]:
            st.info("Translating...")
            translated = translator.translate(text, dest=translate_languages[output_lang])
            text = translated.text

        st.success("✅ Done!")

        st.subheader("📜 Final Text")
        st.write(text)

        srt_data = generate_srt(text)

        st.subheader("📝 Subtitle Preview")
        st.text_area("SRT Output", srt_data, height=300)

        st.download_button("⬇ Download TXT", text, file_name="transcript.txt")
        st.download_button("⬇ Download SRT", srt_data, file_name="subtitles.srt")

    else:
        st.error(text)