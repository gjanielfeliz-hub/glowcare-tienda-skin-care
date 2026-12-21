"""Demostración local: una línea por pedido y una instancia compartida."""
from threading import Lock
from semana_iii.GlowCare_Pagos_Strategy import EstadoPago, crear_modulo


class Compras:
    def __init__(self, stock, pasarela):
        self.stock = dict(stock)
        self.pagos = crear_modulo(pasarela)
        self.pedidos = {}
        self.lock = Lock()

    def comprar(self, pedido, producto, cantidad, solicitud):
        if not pedido or not pedido.strip() or type(cantidad) is not int or cantidad < 1:
            return "DATOS_INVALIDOS"
        datos = (producto, cantidad, solicitud)
        with self.lock:
            # Un reintento conserva el mismo identificador, incluso sin stock.
            if pedido in self.pedidos:
                originales, estado = self.pedidos[pedido]
                return estado if datos == originales else "PEDIDO_EN_CONFLICTO"
            if self.stock.get(producto, 0) < cantidad:
                return "SIN_DISPONIBILIDAD"
            self.stock[producto] -= cantidad
            self.pedidos[pedido] = (datos, "POR_VERIFICAR")
            pago = self.pagos.procesar("tarjeta", solicitud)
            if pago.estado == EstadoPago.ERROR_AUTORIZACION:
                return "POR_VERIFICAR"
            if not pago.permite_confirmar_compra:
                self.stock[producto] += cantidad
            estado = pago.estado.name
            self.pedidos[pedido] = (datos, estado)
            return estado
