import argparse
from pathlib import Path
import tempfile
import threading
import unittest
from unittest.mock import patch
import numpy as np
import soundfile as sf
from piano_player.cli import _play


class SessionTests(unittest.TestCase):
    def test_plugin_rendering_stays_on_main_thread_and_writer_finishes(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'fixture.wav'
            sf.write(path,np.ones((1200,2),dtype='float32')*.02,1000,subtype='FLOAT')
            calls=[]
            written=[]
            class Sink:
                def __init__(self,**kwargs): pass
                def __enter__(self): return self
                def __exit__(self,*args): pass
                def write(self,a): written.append(a.copy()); return False
            def generate(*args, **kwargs):
                self.assertIs(threading.current_thread(),threading.main_thread())
                calls.append((args[1], kwargs["coherence"])); return {'tonic':0},path
            args=argparse.Namespace(seed=1,bars=16,output=directory,forever=False,pieces=2,
                                    keep=True,coherence=.25)
            with patch('piano_player.cli.generate',generate),patch('sounddevice.OutputStream',Sink):
                _play(None,args)
            self.assertEqual(calls,[(1,.25),(2,.25)])
            # 1200 + 1200 samples minus the 400 sample overlapping decay.
            self.assertEqual(sum(len(a) for a in written),2000)

    def test_render_failure_finishes_the_current_tail(self):
        with tempfile.TemporaryDirectory() as directory:
            path=Path(directory)/'fixture.wav'
            sf.write(path,np.ones((1200,2),dtype='float32')*.02,1000,subtype='FLOAT')
            written=[]
            class Sink:
                def __init__(self,**kwargs): pass
                def __enter__(self): return self
                def __exit__(self,*args): pass
                def write(self,a): written.append(a.copy()); return False
            calls=iter([({'tonic':0},path),RuntimeError('plugin failure')])
            def generate(*args, **kwargs):
                result=next(calls)
                if isinstance(result,Exception): raise result
                return result
            args=argparse.Namespace(seed=1,bars=16,output=directory,forever=False,pieces=2,keep=True)
            with patch('piano_player.cli.generate',generate),patch('sounddevice.OutputStream',Sink):
                with self.assertRaisesRegex(RuntimeError,'plugin failure'):
                    _play(None,args)
            self.assertEqual(sum(len(a) for a in written),1200)
