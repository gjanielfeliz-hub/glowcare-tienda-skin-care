"""Demostración académica de RF-05. Ejecutar con Python 3.10 o posterior."""

from dataclasses import dataclass
from decimal import Decimal
from enum import Enum
from threading import Lock
from typing import Mapping, Protocol
import unittest


class EstadoPago(Enum):
    APROBADO = "aprobado"
    PENDIENTE_DE_COBRO = "pendiente de cobro"
    DATOS_INVALIDOS = "datos inválidos"
    RECHAZADO = "rechazado"
    ERROR_AUTORIZACION = "error de autorización"
    METODO_NO_DISPONIBLE = "método no disponible"


@dataclass(frozen=True)
class SolicitudPago:
    monto: Decimal
    referencia_demo: str = ""


@dataclass(frozen=True)
class ResultadoPago:
    estado: EstadoPago
    permite_confirmar_compra: bool = False


class EstrategiaPago(Protocol):
    def procesar(self, solicitud: SolicitudPago) -> ResultadoPago:
        ...


class Pasarela(Protocol):
    """La implementación debe admitir llamadas concurrentes de pedidos distintos."""
    def autorizar(self, monto: Decimal, referencia_demo: str) -> bool:
        ...


class PasarelaSimulada:
    def __init__(self):
        self.intentos = 0
        self._lock = Lock()

    def autorizar(self, monto: Decimal, referencia_demo: str) -> bool:
        with self._lock:
            self.intentos += 1
        return monto > 0 and referencia_demo == "DEMO-APRUEBA"


class PagoConTarjeta:
    def __init__(self, pasarela: Pasarela):
        self.pasarela = pasarela

    def procesar(self, solicitud: SolicitudPago) -> ResultadoPago:
        if solicitud.referencia_demo not in {"DEMO-APRUEBA", "DEMO-RECHAZA"}:
            return ResultadoPago(EstadoPago.DATOS_INVALIDOS)

        return self._autorizar_pago(solicitud)

    def _autorizar_pago(self, solicitud: SolicitudPago) -> ResultadoPago:
        try:
            autorizado = self.pasarela.autorizar(
                solicitud.monto, solicitud.referencia_demo
            )
        except (TimeoutError, ConnectionError):
            return ResultadoPago(EstadoPago.ERROR_AUTORIZACION)

        if autorizado:
            return ResultadoPago(EstadoPago.APROBADO, permite_confirmar_compra=True)
        return ResultadoPago(EstadoPago.RECHAZADO)


class PagoContraEntrega:
    def procesar(self, solicitud: SolicitudPago) -> ResultadoPago:
        return ResultadoPago(
            EstadoPago.PENDIENTE_DE_COBRO, permite_confirmar_compra=True
        )


class ModuloPago:
    def __init__(self, estrategias: Mapping[str, EstrategiaPago]):
        self.estrategias = dict(estrategias)

    def procesar(self, metodo: str, solicitud: SolicitudPago) -> ResultadoPago:
        estrategia = self.estrategias.get(metodo)
        if estrategia is None:
            return ResultadoPago(EstadoPago.METODO_NO_DISPONIBLE)

        if not solicitud.monto.is_finite() or solicitud.monto <= 0:
            return ResultadoPago(EstadoPago.DATOS_INVALIDOS)

        return estrategia.procesar(solicitud)


def crear_modulo(pasarela: Pasarela) -> ModuloPago:
    return ModuloPago({
        "tarjeta": PagoConTarjeta(pasarela),
        "contra_entrega": PagoContraEntrega(),
    })


class PruebasModuloPago(unittest.TestCase):
    def setUp(self):
        self.pasarela = PasarelaSimulada()
        self.modulo = crear_modulo(self.pasarela)
        self.monto = Decimal("1450.00")

    def test_01_tarjeta_aprobada(self):
        resultado = self.modulo.procesar(
            "tarjeta", SolicitudPago(self.monto, "DEMO-APRUEBA")
        )
        self.assertEqual(resultado, ResultadoPago(EstadoPago.APROBADO, True))
        self.assertEqual(self.pasarela.intentos, 1)

    def test_02_tarjeta_sin_referencia_valida(self):
        resultado = self.modulo.procesar("tarjeta", SolicitudPago(self.monto))
        self.assertEqual(resultado, ResultadoPago(EstadoPago.DATOS_INVALIDOS))
        self.assertEqual(self.pasarela.intentos, 0)

    def test_03_cambiar_metodo_despues_del_rechazo(self):
        rechazo = self.modulo.procesar(
            "tarjeta", SolicitudPago(self.monto, "DEMO-RECHAZA")
        )
        self.assertEqual(rechazo, ResultadoPago(EstadoPago.RECHAZADO))

        alternativa = self.modulo.procesar("contra_entrega", SolicitudPago(self.monto))
        self.assertEqual(alternativa, ResultadoPago(EstadoPago.PENDIENTE_DE_COBRO, True))
        self.assertEqual(self.pasarela.intentos, 1)

    def test_04_contra_entrega_sin_pasarela(self):
        resultado = self.modulo.procesar("contra_entrega", SolicitudPago(self.monto))
        self.assertEqual(resultado, ResultadoPago(EstadoPago.PENDIENTE_DE_COBRO, True))
        self.assertEqual(self.pasarela.intentos, 0)

    def test_05_metodo_desconocido(self):
        resultado = self.modulo.procesar("otro", SolicitudPago(self.monto))
        self.assertEqual(resultado, ResultadoPago(EstadoPago.METODO_NO_DISPONIBLE))
        self.assertEqual(self.pasarela.intentos, 0)

    def test_06_monto_invalido_en_ambos_metodos(self):
        for metodo in ("tarjeta", "contra_entrega"):
            for monto in (Decimal("0"), Decimal("-1"), Decimal("NaN"), Decimal("Inf")):
                with self.subTest(metodo=metodo, monto=monto):
                    resultado = self.modulo.procesar(
                        metodo, SolicitudPago(monto, "DEMO-APRUEBA")
                    )
                    self.assertEqual(resultado, ResultadoPago(EstadoPago.DATOS_INVALIDOS))
        self.assertEqual(self.pasarela.intentos, 0)

    def test_07_estrategia_inyectada(self):
        class EstrategiaDePrueba:
            def procesar(self, solicitud: SolicitudPago) -> ResultadoPago:
                return ResultadoPago(EstadoPago.PENDIENTE_DE_COBRO, True)

        modulo = ModuloPago({"metodo_de_prueba": EstrategiaDePrueba()})
        resultado = modulo.procesar("metodo_de_prueba", SolicitudPago(self.monto))
        self.assertEqual(resultado, ResultadoPago(EstadoPago.PENDIENTE_DE_COBRO, True))


if __name__ == "__main__":
    unittest.main(verbosity=2)
