"""Testes no modo simulado e com um cliente falso do Bedrock. Não chamam a AWS."""
import os
import pathlib
import sys
import types
import unittest
from unittest import mock

os.environ["MODO"] = "simulado"
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

import triagem  # noqa: E402

CASOS = [
    ("Meu cardápio sumiu do link e os clientes não conseguem pedir!!", "cardapio", "critica", "pt"),
    ("Hola, la impresora no imprime los pedidos desde ayer. ¿Qué hago?", "impressao", "alta", "es"),
    ("Oi! Como faço para colocar um adicional no produto?", "cardapio", "baixa", "pt"),
    ("Fui cobrado duas vezes pelo plano. Quero meu dinheiro de volta.", "cobranca_plano", "alta", "pt"),
]


class Simulado(unittest.TestCase):
    def setUp(self):
        p = mock.patch("time.sleep")
        p.start()
        self.addCleanup(p.stop)

    def test_casos_conhecidos(self):
        for mensagem, tema, urgencia, idioma in CASOS:
            with self.subTest(mensagem):
                t, _ = triagem.triar(mensagem)
                self.assertEqual((t.tema, t.urgencia, t.idioma), (tema, urgencia, idioma))

    def test_mensagem_sem_pista_nao_inventa_tema(self):
        t, _ = triagem.triar("xyz")
        self.assertEqual((t.tema, t.urgencia), ("outro", "media"))

    def test_custo(self):
        with mock.patch.object(triagem, "MODELO", "anthropic.claude-opus-5-5"):
            self.assertAlmostEqual(triagem.estimar_custo({"entrada": 1_000_000, "saida": 0}), 4.0)
        with mock.patch.object(triagem, "MODELO", "desconhecido"):
            self.assertIsNone(triagem.estimar_custo({"entrada": 1, "saida": 1}))


class Bedrock(unittest.TestCase):
    def cliente(self, **resposta):
        uso = types.SimpleNamespace(input_tokens=10, output_tokens=5)
        r = types.SimpleNamespace(usage=uso, **resposta)
        return types.SimpleNamespace(messages=types.SimpleNamespace(parse=lambda **_: r))

    def test_recusa_vira_erro_proprio(self):
        with mock.patch.object(triagem, "MODO", "bedrock"), self.assertRaises(triagem.TriagemRecusada):
            triagem.triar("oi", self.cliente(stop_reason="refusal", parsed_output=None))

    def test_devolve_triagem_e_uso(self):
        with mock.patch.object(triagem, "MODO", "bedrock"):
            saida, uso = triagem.triar("oi", self.cliente(stop_reason="end_turn", parsed_output="ok"))
        self.assertEqual((saida, uso), ("ok", {"entrada": 10, "saida": 5}))


if __name__ == "__main__":
    unittest.main()
