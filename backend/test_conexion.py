import unittest
from decimal import Decimal
from unittest.mock import Mock
from semana_iii.GlowCare_Pagos_Strategy import crear_modulo, SolicitudPago, EstadoPago

class Conexion(unittest.TestCase):
    def test_cp06_conexion_interrumpida(self):
        pasarela = Mock()
        pasarela.autorizar.side_effect = ConnectionError("Conexion interrumpida")
        solicitud = SolicitudPago(Decimal("1250.00"), "DEMO-APRUEBA")
        resultado = crear_modulo(pasarela).procesar("tarjeta", solicitud)
        self.assertEqual(resultado.estado, EstadoPago.ERROR_AUTORIZACION)
        self.assertFalse(resultado.permite_confirmar_compra)
        pasarela.autorizar.assert_called_once_with(solicitud.monto, solicitud.referencia_demo)
