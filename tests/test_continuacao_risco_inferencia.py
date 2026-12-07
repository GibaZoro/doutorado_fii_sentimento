"""Testes com dados SINTÉTICOS: não constituem resultados empíricos."""
import sys
import unittest
from pathlib import Path
import numpy as np
import pandas as pd
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
from gilberto.risco import nearest_psd, downside_cov, historical_cvar
from gilberto.portfolio_stats import circular_block_bootstrap_mean,bootstrap_max_t_superiority

class TestRiscoInferencia(unittest.TestCase):
    def test_psd_downside(self):
        rng=np.random.default_rng(12)
        r=pd.DataFrame(rng.normal(size=(80,3)),columns=list('abc'))
        c=downside_cov(r).to_numpy()
        self.assertTrue(np.linalg.eigvalsh(c).min()>-1e-8)
        self.assertTrue(np.allclose(c,c.T))
    def test_cvar_tail(self):
        x=pd.Series([-0.2,-0.1,0.02,0.1])
        self.assertAlmostEqual(historical_cvar(x,.75),.2)
    def test_bootstrap_reproducible(self):
        x=np.random.default_rng(4).normal(size=70)
        a=circular_block_bootstrap_mean(x,4,120,3)
        b=circular_block_bootstrap_mean(x,4,120,3)
        self.assertEqual(a,b)
    def test_max_t_reproducible(self):
        rng=np.random.default_rng(15)
        d=pd.DataFrame(rng.normal(size=(100,2)),columns=['x','y'])
        a=bootstrap_max_t_superiority(d,5,125,123)
        b=bootstrap_max_t_superiority(d,5,125,123)
        self.assertEqual(a,b)
        self.assertTrue(0<=a['p_value']<=1)
    def test_invalid_sample_rejected(self):
        with self.assertRaises(ValueError):
            circular_block_bootstrap_mean([1.,2.],1,150,1)

if __name__=='__main__':unittest.main()
