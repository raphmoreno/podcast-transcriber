import os
import tempfile
import requests
from pydub import AudioSegment
from typing import List, Optional
import gdown
import assemblyai as aai
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Configure AssemblyAI
aai.settings.api_key = os.getenv("ASSEMBLY_API_KEY")

def download_audio(url: str, output_path: str) -> bool:
    """Download audio file from URL"""
    try:
        if 'drive.google.com' in url:
            print("Downloading from Google Drive using gdown...")
            gdown.download(url, output_path, quiet=False, fuzzy=True)
            return True

        # For other URLs, use regular download
        response = requests.get(url, stream=True)
        response.raise_for_status()
        
        with open(output_path, 'wb') as f:
            for chunk in response.iter_content(chunk_size=8192):
                if chunk:
                    f.write(chunk)
        
        return True
    except Exception as e:
        print(f"Error downloading file: {e}")
        return False

def combine_speakers_to_multichannel(speaker_files: List[str], output_path: str) -> bool:
    """Combine individual speaker WAV files into a multi-channel MP3"""
    try:
        print("Loading speaker audio files...")
        speaker_audios = []
        max_length = 0

        # Load all speaker audio files and find the longest duration
        for file in speaker_files:
            audio = AudioSegment.from_wav(file)
            # Ensure consistent frame rate and sample width
            if not speaker_audios:
                frame_rate = audio.frame_rate
                sample_width = audio.sample_width
            else:
                audio = audio.set_frame_rate(frame_rate).set_sample_width(sample_width)
            speaker_audios.append(audio)
            max_length = max(max_length, len(audio))

        # Ensure max_length is divisible by 4 (common sample alignment)
        max_length = (max_length // 4) * 4

        print("Aligning and padding audio segments...")
        # Pad shorter audio files with silence to match the longest one
        aligned_audios = []
        for audio in speaker_audios:
            if len(audio) < max_length:
                padding_ms = max_length - len(audio)
                padding = AudioSegment.silent(
                    duration=padding_ms,
                    frame_rate=frame_rate
                )
                padded_audio = audio + padding
                # Ensure exact length
                if len(padded_audio) > max_length:
                    padded_audio = padded_audio[:max_length]
                aligned_audios.append(padded_audio)
            else:
                # Trim if longer
                aligned_audios.append(audio[:max_length])

        # Combine into multi-channel audio
        print("Combining into multi-channel audio...")
        try:
            combined = AudioSegment.from_mono_audiosegments(*aligned_audios)
        except Exception as e:
            print(f"Error during combination, trying alternative method: {e}")
            # Alternative method: create a new empty multi-channel audio
            first_audio = aligned_audios[0]
            combined = AudioSegment.silent(
                duration=len(first_audio),
                frame_rate=first_audio.frame_rate
            ).set_channels(len(aligned_audios))
            
            # Manually combine the channels
            for i, audio in enumerate(aligned_audios):
                combined = combined.overlay(audio, position=0, gain_during_overlay=0)

        # Export as MP3
        print("Exporting multi-channel MP3...")
        combined.export(output_path, format="mp3")
        print(f"Successfully created multi-channel audio with {len(speaker_audios)} channels")
        return True

    except Exception as e:
        print(f"Error combining speaker audio: {e}")
        return False

def transcribe_audio(audio_path: str, num_speakers: int) -> Optional[aai.Transcript]:
    """Transcribe audio using AssemblyAI with speaker diarization"""
    try:
        print("Configuring transcription...")
        config = aai.TranscriptionConfig(
            multichannel=True,
            language_code="fr"
        )

        print("Starting transcription...")
        transcript = aai.Transcriber(config=config).transcribe(audio_path)

        if transcript.status == "error":
            raise RuntimeError(f"Transcription failed: {transcript.error}")

        return transcript

    except Exception as e:
        print(f"Error during transcription: {e}")
        return None

def format_transcript(transcript: aai.Transcript) -> str:
    """Format the transcript with speaker labels"""
    formatted_text = []
    current_speaker = None

    for utterance in transcript.utterances:
        speaker = f"Speaker {utterance.speaker}"
        text = utterance.text.strip()

        if speaker != current_speaker:
            formatted_text.append(f"\n[{speaker}]")
            current_speaker = speaker

        formatted_text.append(text)

    return " ".join(formatted_text)

def main():
    # Get URLs for all audio files
    combined_url = input("Enter the Google Drive URL for the combined WAV file: ")
    num_speakers = int(input("Enter the number of individual speaker files: "))
    speaker_urls = []
    for i in range(num_speakers):
        url = input(f"Enter the Google Drive URL for speaker {i+1}'s WAV file: ")
        speaker_urls.append(url)

    # Create temporary directory for processing
    with tempfile.TemporaryDirectory() as temp_dir:
        # Download all audio files
        combined_path = os.path.join(temp_dir, "combined.wav")
        print("\nDownloading combined audio file...")
        if not download_audio(combined_url, combined_path):
            return

        speaker_paths = []
        for i, url in enumerate(speaker_urls):
            speaker_path = os.path.join(temp_dir, f"speaker_{i+1}.wav")
            print(f"\nDownloading speaker {i+1} audio file...")
            if not download_audio(url, speaker_path):
                return
            speaker_paths.append(speaker_path)

        # Combine speaker files into multi-channel audio
        multichannel_path = os.path.join(temp_dir, "multichannel.mp3")
        if not combine_speakers_to_multichannel(speaker_paths, multichannel_path):
            return

        # Transcribe the audio
        print("\nStarting transcription process...")
        transcript = transcribe_audio(multichannel_path, num_speakers)
        if not transcript:
            return

        # Save the unformatted transcript
        unformatted_output_file = "unformatted_transcription.txt"
        try:
            with open(unformatted_output_file, "w", encoding="utf-8") as f:
                f.write(transcript.text)
            print(f"\nUnformatted transcription saved to {unformatted_output_file}")
        except Exception as e:
            print(f"Error saving unformatted transcription: {e}")
            return

        # Format and save the formatted transcript
        formatted_transcript = format_transcript(transcript)
        formatted_output_file = "transcription.txt"
        try:
            with open(formatted_output_file, "w", encoding="utf-8") as f:
                f.write(formatted_transcript)
            print(f"\nTranscription complete! Results saved to {formatted_output_file}")
        except Exception as e:
            print(f"Error saving formatted transcription: {e}")

if __name__ == "__main__":
    main() 