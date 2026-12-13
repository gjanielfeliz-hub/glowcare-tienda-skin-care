"""Cinco casos de prueba del requisito RF-05 de GlowCare."""

import importlib
import sys
import unittest
from decimal import Decimal

etapa = sys.argv.pop(1)
pagos = importlib.import_module(f"{etapa}.GlowCare_Pagos_Strategy")


class PasarelaConTimeout:
    def __init__(self):
        self.intentos = 0

    def autorizar(self, monto, referencia_demo):
        self.intentos += 1
        raise TimeoutError("La pasarela no respondió a tiempo")


class PruebasRF05(unittest.TestCase):
    def setUp(self):
        self.pasarela = pagos.PasarelaSimulada()
        self.modulo = pagos.crear_modulo(self.pasarela)
        self.monto = Decimal("1450.00")

    def verificar_resultado(self, resultado, estado, confirma=False):
        self.assertEqual(resultado.estado.name, estado)
        self.assertIs(resultado.permite_confirmar_compra, confirma)

    def test_cp01_autorizar_tarjeta(self):
        for monto in (self.monto, Decimal("0.01")):
            with self.subTest(escenario="aprobación", monto=monto):
                pasarela = pagos.PasarelaSimulada()
                modulo = pagos.crear_modulo(pasarela)
                resultado = modulo.procesar(
                    "tarjeta", pagos.SolicitudPago(monto, "DEMO-APRUEBA")
                )
                self.verificar_resultado(resultado, "APROBADO", True)
                self.assertEqual(pasarela.intentos, 1)

        with self.subTest(escenario="pasarela sin respuesta"):
            pasarela = PasarelaConTimeout()
            modulo = pagos.crear_modulo(pasarela)
            resultado = modulo.procesar(
                "tarjeta", pagos.SolicitudPago(self.monto, "DEMO-APRUEBA")
            )
            self.verificar_resultado(resultado, "ERROR_AUTORIZACION")
            self.assertEqual(pasarela.intentos, 1)

    def test_cp02_corregir_referencia(self):
        estrategia = pagos.PagoConTarjeta(self.pasarela)
        for referencia in ("", "DEMO-OTRA"):
            with self.subTest(referencia=referencia):
                resultado = estrategia.procesar(
                    pagos.SolicitudPago(self.monto, referencia)
                )
                self.verificar_resultado(resultado, "DATOS_INVALIDOS")
                self.assertEqual(self.pasarela.intentos, 0)

        resultado = estrategia.procesar(
            pagos.SolicitudPago(self.monto, "DEMO-APRUEBA")
        )
        self.verificar_resultado(resultado, "APROBADO", True)
        self.assertEqual(self.pasarela.intentos, 1)

    def test_cp03_cambiar_de_metodo(self):
        rechazo = self.modulo.procesar(
            "tarjeta", pagos.SolicitudPago(self.monto, "DEMO-RECHAZA")
        )
        self.verificar_resultado(rechazo, "RECHAZADO")
        self.assertEqual(self.pasarela.intentos, 1)

        alternativa = self.modulo.procesar(
            "contra_entrega", pagos.SolicitudPago(self.monto)
        )
        self.verificar_resultado(alternativa, "PENDIENTE_DE_COBRO", True)
        self.assertEqual(self.pasarela.intentos, 1)

    def test_cp04_seleccionar_contra_entrega(self):
        solicitud = pagos.SolicitudPago(self.monto)
        with self.subTest(nivel="unitaria"):
            resultado = pagos.PagoContraEntrega().procesar(solicitud)
            self.verificar_resultado(resultado, "PENDIENTE_DE_COBRO", True)

        with self.subTest(nivel="integración"):
            resultado = self.modulo.procesar("contra_entrega", solicitud)
            self.verificar_resultado(resultado, "PENDIENTE_DE_COBRO", True)
            self.assertEqual(self.pasarela.intentos, 0)

    def test_cp05_validar_solicitud(self):
        resultado = self.modulo.procesar(
            "otro", pagos.SolicitudPago(self.monto)
        )
        self.verificar_resultado(resultado, "METODO_NO_DISPONIBLE")
        self.assertEqual(self.pasarela.intentos, 0)

        for metodo in ("tarjeta", "contra_entrega"):
            for monto in ("0", "-1", "NaN", "Infinity"):
                with self.subTest(metodo=metodo, monto=monto):
                    resultado = self.modulo.procesar(
                        metodo, pagos.SolicitudPago(Decimal(monto), "DEMO-APRUEBA")
                    )
                    self.verificar_resultado(resultado, "DATOS_INVALIDOS")
                    self.assertEqual(self.pasarela.intentos, 0)


if __name__ == "__main__":
    unittest.main(verbosity=2)
