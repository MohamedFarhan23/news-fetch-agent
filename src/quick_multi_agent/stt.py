from whisper import transcribe,load_model
from pathlib import Path
import sounddevice as sd
import numpy as np


#---------Pre processing files
# current_dir=Path(__file__).parent.resolve()
#
# bliz_path= current_dir/"samples/mp3/blizzard_biased"

#---------------WHISPER

model=load_model('small')
#
# overall_texts=" "
# for audio_clip_path in bliz_path.iterdir():
#     audio=transcribe(model=model,audio=str(audio_clip_path))
#     print(f"Audio-file, {audio_clip_path.stem}",audio["text"])
#     overall_texts+= audio["text"]
#
SAMPLE_RATE=16000
DURATION=5

def start_recording():
    recording_binary=sd.rec(int(DURATION*SAMPLE_RATE),samplerate=SAMPLE_RATE,channels=1,dtype="float32")
    print('Recording started')
    sd.wait()
    print('Finished')
    return speech_to_text(recording_binary)

def speech_to_text(recording_binary):
    recorded_text=transcribe(model=model,audio=recording_binary.flatten(),fp16=False)
    return recorded_text['text']
