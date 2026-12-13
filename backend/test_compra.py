import unittest
from concurrent.futures import ThreadPoolExecutor
from decimal import Decimal
from unittest.mock import Mock
from compra import Compras
from semana_iii.GlowCare_Pagos_Strategy import PasarelaSimulada, SolicitudPago


class PruebasCompra(unittest.TestCase):
    def setUp(self):
        self.p = PasarelaSimulada()
        self.c = Compras({"solar": 1}, self.p)
        self.s = SolicitudPago(Decimal("1250"), "DEMO-APRUEBA")

    def pagar(self, pedido="GC-07", cantidad=1):
        return self.c.comprar(pedido, "solar", cantidad, self.s)

    def test_cp07_stock_insuficiente(self):
        self.assertEqual(self.pagar(cantidad=2), "SIN_DISPONIBILIDAD")
        self.assertEqual((self.p.intentos, self.c.stock["solar"]), (0, 1))

    def test_cp08_doble_clic(self):
        self.assertEqual(self.pagar(), "APROBADO")
        self.assertEqual(self.pagar(), "APROBADO")
        self.assertEqual((self.p.intentos, self.c.stock["solar"]), (1, 0))

    def test_cp09_desconexion_y_reintento(self):
        for error in (ConnectionError, TimeoutError):
            p = Mock()
            p.autorizar.side_effect = error
            self.c = Compras({"solar": 1}, p)
            self.assertEqual(self.pagar(), "POR_VERIFICAR")
            self.assertEqual(self.pagar(), "POR_VERIFICAR")
            self.assertEqual(self.c.stock["solar"], 0)
            p.autorizar.assert_called_once()

    def test_cp10_rechazo_libera_reserva(self):
        self.s = SolicitudPago(Decimal("1250"), "DEMO-RECHAZA")
        self.assertEqual(self.pagar(), "RECHAZADO")
        self.assertEqual(self.c.stock["solar"], 1)

    def test_cp11_otro_pedido_sin_unidades(self):
        self.pagar()
        self.assertEqual(self.pagar("GC-08"), "SIN_DISPONIBILIDAD")
        self.assertEqual(self.p.intentos, 1)

    def test_cp12_mismo_id_con_datos_distintos(self):
        self.pagar()
        self.assertEqual(self.pagar(cantidad=2), "PEDIDO_EN_CONFLICTO")
        self.assertEqual(self.p.intentos, 1)

    def test_cp13_solicitudes_simultaneas(self):
        with ThreadPoolExecutor(2) as grupo:
            estados = list(grupo.map(self.pagar, ["GC-07", "GC-07"]))
        self.assertEqual(estados, ["APROBADO", "APROBADO"])
        self.assertEqual((self.p.intentos, self.c.stock["solar"]), (1, 0))
