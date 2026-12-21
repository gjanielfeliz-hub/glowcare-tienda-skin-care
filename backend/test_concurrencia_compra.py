"""Pruebas de regresión de la optimización de Semana VIII."""
import unittest
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from decimal import Decimal
from compra import Compras
from semana_iii.GlowCare_Pagos_Strategy import SolicitudPago, PasarelaSimulada


class PasarelaBloqueada(PasarelaSimulada):
    def __init__(self, resultado=True, error=None):
        super().__init__()
        self.entrada = Event()
        self.liberar = Event()
        self.resultado = resultado
        self.error = error

    def autorizar(self, monto, referencia_demo):
        super().autorizar(monto, referencia_demo)
        self.entrada.set()
        if not self.liberar.wait(timeout=5):
            raise AssertionError("No se liberó la pasarela de prueba")
        if self.error:
            raise self.error
        return self.resultado


class PruebasConcurrenciaCompra(unittest.TestCase):
    def setUp(self):
        self.s = SolicitudPago(Decimal("1250"), "DEMO-APRUEBA")

    def test_cp14_pedidos_independientes_concurrentes(self):
        class PasarelaConcurrente(PasarelaSimulada):
            def __init__(self):
                super().__init__()
                self.barrera = Barrier(2)

            def autorizar(self, monto, referencia_demo):
                self.barrera.wait(timeout=5)  # ambos pagos deben entrar
                return super().autorizar(monto, referencia_demo)

        p = PasarelaConcurrente()
        c = Compras({"solar": 2}, p)
        with ThreadPoolExecutor(2) as g:
            estados = list(g.map(lambda i: c.comprar(i, "solar", 1, self.s), ["A", "B"]))
        self.assertEqual(estados, ["APROBADO", "APROBADO"])
        self.assertEqual((p.intentos, c.stock["solar"]), (2, 0))

    def test_cp15_reintento_en_curso_sin_doble_cobro(self):
        p = PasarelaBloqueada()
        c = Compras({"solar": 1}, p)
        with ThreadPoolExecutor(2) as g:
            primero = g.submit(c.comprar, "A", "solar", 1, self.s)
            try:
                self.assertTrue(p.entrada.wait(timeout=5))
                # Instrumenta el evento para comprobar que el duplicado llega a esperar.
                espera = c.en_proceso["A"]
                llego = Event()
                original_wait = espera.wait
                def observar(*args, **kwargs):
                    llego.set()
                    return original_wait(*args, **kwargs)
                espera.wait = observar
                duplicado = g.submit(c.comprar, "A", "solar", 1, self.s)
                self.assertTrue(llego.wait(timeout=5))
                self.assertFalse(duplicado.done())
                self.assertEqual(p.intentos, 1)
                self.assertEqual(c.comprar("A", "solar", 2, self.s), "PEDIDO_EN_CONFLICTO")
            finally:
                p.liberar.set()
            self.assertEqual(primero.result(timeout=5), "APROBADO")
            self.assertEqual(duplicado.result(timeout=5), "APROBADO")
        self.assertEqual((p.intentos, c.stock["solar"]), (1, 0))

    def test_cp16_reserva_impide_sobreventa_durante_pago(self):
        p = PasarelaBloqueada()
        c = Compras({"solar": 1}, p)
        with ThreadPoolExecutor(2) as g:
            primero = g.submit(c.comprar, "A", "solar", 1, self.s)
            try:
                self.assertTrue(p.entrada.wait(timeout=5))
                otro = g.submit(c.comprar, "B", "solar", 1, self.s)
                self.assertEqual(otro.result(timeout=2), "SIN_DISPONIBILIDAD")
                self.assertEqual(p.intentos, 1)
            finally:
                p.liberar.set()
            self.assertEqual(primero.result(timeout=5), "APROBADO")
        self.assertEqual(c.stock["solar"], 0)

    def test_cp17_rechazo_durante_pago_restituye_stock(self):
        p = PasarelaBloqueada(resultado=False)
        c = Compras({"solar": 1}, p)
        with ThreadPoolExecutor(1) as g:
            primero = g.submit(c.comprar, "A", "solar", 1, self.s)
            try:
                self.assertTrue(p.entrada.wait(timeout=5))
                self.assertEqual(c.stock["solar"], 0)
            finally:
                p.liberar.set()
            self.assertEqual(primero.result(timeout=5), "RECHAZADO")
        self.assertEqual(c.stock["solar"], 1)
        self.assertEqual(c.comprar("A", "solar", 1, self.s), "RECHAZADO")
        self.assertEqual(p.intentos, 1)

    def test_cp18_excepcion_inesperada_libera_espera(self):
        p = PasarelaBloqueada(error=RuntimeError("fallo simulado"))
        c = Compras({"solar": 1}, p)
        with ThreadPoolExecutor(2) as g:
            primero = g.submit(c.comprar, "A", "solar", 1, self.s)
            try:
                self.assertTrue(p.entrada.wait(timeout=5))
                espera = c.en_proceso["A"]
                llego = Event()
                original_wait = espera.wait
                def observar(*args, **kwargs):
                    llego.set()
                    return original_wait(*args, **kwargs)
                espera.wait = observar
                duplicado = g.submit(c.comprar, "A", "solar", 1, self.s)
                self.assertTrue(llego.wait(timeout=5))
            finally:
                p.liberar.set()
            with self.assertRaises(RuntimeError):
                primero.result(timeout=5)
            self.assertEqual(duplicado.result(timeout=5), "POR_VERIFICAR")
        self.assertEqual((p.intentos, c.stock["solar"]), (1, 0))
        self.assertEqual(c.en_proceso, {})


if __name__ == "__main__":
    unittest.main(verbosity=2)
