import os
import shutil
import warnings
from pydub import AudioSegment
from dotenv import load_dotenv

# Google API libraries for text and speech
import google.generativeai as genai
from google.cloud import texttospeech

# --- 1. Setup and Configuration ---
# Load environment variables from the .env file
load_dotenv()

# Check for FFmpeg installation before starting
def check_ffmpeg_installed():
    """Checks if FFmpeg is installed and accessible via the system PATH."""
    if shutil.which("ffmpeg") is None:
        warnings.warn("FFmpeg is not installed or not in your system's PATH. "
                      "Audio combining will fail. Please install it.", RuntimeWarning)

# Configure the Gemini API client for text generation
# Replace 'gemini-1.5-pro' with another model if you don't have access
genai.configure(api_key=os.environ.get("GEMINI_API_KEY"))

# Configure the Google Cloud Text-to-Speech client for audio generation
try:
    tts_client = texttospeech.TextToSpeechClient()
except Exception as e:
    print(f"Error initializing Google TTS client: {e}")
    print("Ensure GOOGLE_APPLICATION_CREDENTIALS environment variable is set correctly.")
    exit()

# --- 2. Core Functions ---
def generate_llm_answers(prompt):
    """Generates answers for the host using the Google Gemini Pro model."""
    try:
        model = genai.GenerativeModel("gemini-1.5-pro")
        response = model.generate_content(prompt)
        return response.text.strip().split('\n')
    except Exception as e:
        print(f"Error generating LLM answers: {e}")
        print("Using fallback answers.")
        return [
            "The defense, especially the linebackers, really stepped up. We saw a remarkable jump in tackles for a loss and overall sacks. That aggressive, coordinated effort was the clear-cut reason for their success on that side of the ball.",
            "The passing game was solid, but their rushing attack struggled, and it really hurt their red zone efficiency. They’d drive down the field, but without a reliable run game, teams could just drop everyone back in coverage, making it tough to score touchdowns instead of settling for field goals.",
            "It's all about the offense. They have to get the offensive line working together to boost that run game. And secondly, they need to build a more versatile red zone playbook. If they can fix those two things, they'll be in a much better position to win more games."
        ]

def generate_tts_audio(text, speaker_voice_name, output_path):
    """Generates an MP3 audio file from text using Google Cloud's TTS API."""
    try:
        synthesis_input = texttospeech.SynthesisInput(text=text)
        voice = texttospeech.VoiceSelectionParams(
            language_code="en-US",
            name=speaker_voice_name
        )
        audio_config = texttospeech.AudioConfig(
            audio_encoding=texttospeech.AudioEncoding.MP3
        )
        response = tts_client.synthesize_speech(
            input=synthesis_input, voice=voice, audio_config=audio_config
        )
        with open(output_path, 'wb') as out:
            out.write(response.audio_content)
        print(f"Successfully generated audio: {output_path}")
    except Exception as e:
        print(f"Error generating TTS audio for voice '{speaker_voice_name}': {e}")
        print("This could be due to a configuration issue or a voice name that doesn't exist.")

def combine_audio_clips(output_dir, num_clips):
    """Combines individual audio files into a single interview."""
    try:
        full_interview = AudioSegment.silent(duration=500)
        for i in range(1, num_clips + 1):
            interviewer_clip_path = os.path.join(output_dir, f"interviewer_{i}.mp3")
            host_clip_path = os.path.join(output_dir, f"host_{i}.mp3")
            interviewer_clip = AudioSegment.from_mp3(interviewer_clip_path)
            host_clip = AudioSegment.from_mp3(host_clip_path)
            pause = AudioSegment.silent(duration=750)
            full_interview += interviewer_clip + pause + host_clip + pause
        final_audio_path = os.path.join(output_dir, "final_interview.mp3")
        full_interview.export(final_audio_path, format="mp3")
        print(f"\nFinal interview audio saved to: {final_audio_path}")
    except FileNotFoundError:
        print("Audio files not found. Please ensure they were generated successfully.")
    except Exception as e:
        print(f"Error combining audio files: {e}")

# --- 3. Main Execution Logic ---
if __name__ == "__main__":
    check_ffmpeg_installed()

    # Define the LLM prompt and interview questions
    llm_prompt = """You are a sports analyst. Based on the following information, write concise, informative answers to these three questions. Your answers should sound like they're from an expert being interviewed. Information: - Syracuse football's defense and linebackers improved last season, leading to more tackles for a loss and sacks. - The offense struggled with its rushing attack and red zone efficiency despite a strong passing game. - For a successful upcoming season, they must improve offensive line cohesion to boost the run game and develop a more versatile red zone playbook. Questions: 1. What were the key factors behind last season's standout defense? 2. Where did the offense fall short, despite a strong passing game? 3. What are the two main things Syracuse needs to focus on for a successful season ahead? Your response should be only the three answers, separated by newlines, with no additional commentary or text."""
    interviewer_questions = ["Welcome to the 'Orange Report.' Today, we're joined by a sports analyst. First off, last season's defense was a standout. What were the key factors behind that?", "And what about the offense? The passing game looked good, but where did they fall short?", "So, looking ahead, what are the two main things Syracuse needs to focus on for a successful season?"]

    # Define speaker voices from Google Cloud TTS
    interviewer_voice_name = "en-US-Standard-E"
    host_voice_name = "en-US-Standard-D"

    # Define output directory and create it if it doesn't exist
    output_dir = "interview_audio"
    os.makedirs(output_dir, exist_ok=True)

    # Generate content and audio
    host_answers = generate_llm_answers(llm_prompt)
    for i, question in enumerate(interviewer_questions):
        generate_tts_audio(question, interviewer_voice_name, os.path.join(output_dir, f"interviewer_{i+1}.mp3"))
    for i, answer in enumerate(host_answers):
        generate_tts_audio(answer, host_voice_name, os.path.join(output_dir, f"host_{i+1}.mp3"))

    # Combine all audio into a single file
    combine_audio_clips(output_dir, len(interviewer_questions))