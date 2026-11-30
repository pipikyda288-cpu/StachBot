import unittest
from validation import normalize_steps, validate_start, validate_telegram
from matching import unique_match
import numpy as np

class ValidationTests(unittest.TestCase):
    def test_bad_action(self):
        with self.assertRaises(ValueError): normalize_steps([{'action':'unknown'}])
    def test_bad_steps(self):
        with self.assertRaises(ValueError): normalize_steps({})
    def test_bad_seconds(self):
        for value in ('nan','inf','-1'):
            with self.subTest(value=value), self.assertRaises(ValueError): normalize_steps([{'action':'wait','seconds':value}])
    def test_old_steps(self):
        self.assertEqual(normalize_steps([{'action':'open'}])[0]['image'],'')
    def test_token(self):
        validate_telegram('123:abc_def','-123')
        with self.assertRaises(ValueError): validate_telegram('bad','123')
    def test_invalid_click(self):
        d={'steps':[{'action':'click','x':'-1','y':'0'}],'telegram_enabled':False,'emission_enabled':False}
        with self.assertRaises(ValueError): validate_start(d,[])
    def test_invalid_template(self):
        a=np.zeros((10,10),dtype=np.uint8)
        with self.assertRaises(ValueError): unique_match(a,a)
    def test_large_template(self):
        with self.assertRaises(ValueError): unique_match(np.zeros((5,5),dtype=np.uint8),np.arange(100,dtype=np.uint8).reshape(10,10))
