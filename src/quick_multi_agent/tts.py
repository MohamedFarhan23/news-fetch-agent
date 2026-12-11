
from kokoro import KPipeline
import sounddevice as sd

#-------------kokoro--------------------------

def text_to_speech(text:str):
    pipeline=KPipeline(lang_code="a")
    generator= pipeline(text,voice= "af_heart",speed=1,)

    for gs, ps, audio in generator:
        sd.play(audio.numpy(), samplerate=24000)
        sd.wait()
