"""Transkun: solo piano audio to MIDI with strike strength and pedal. Loaded once, used for many songs."""
from pathlib import Path


class Transcriber:
    def __init__(self):
        import moduleconf
        import torch
        import transkun
        weights = Path(transkun.__file__).parent / 'pretrained'
        module = moduleconf.parseFromFile(str(weights / '2.0.conf'))['Model']
        torch.set_grad_enabled(False)
        self.net = module.module.TransKun(conf=module.config).to('mps')
        state = torch.load(weights / '2.0.pt', map_location='mps')
        self.net.load_state_dict(state['best_state_dict' if 'best_state_dict' in state else 'state_dict'], strict=False)
        self.net.eval()

    def __call__(self, audio, midi):
        """Writes `midi` only once it is complete."""
        import soxr
        import torch
        from transkun.Data import writeMidi
        from transkun.transcribe import readAudio
        midi = Path(midi)
        rate, samples = readAudio(str(audio))
        if rate != self.net.fs:
            samples = soxr.resample(samples, rate, self.net.fs)
        notes = self.net.transcribe(torch.from_numpy(samples).to('mps'), stepInSecond=None,
                                    segmentSizeInSecond=None, discardSecondHalf=False)
        part = midi.with_suffix('.part.mid')
        writeMidi(notes).write(str(part))
        part.rename(midi)
        torch.mps.empty_cache()
