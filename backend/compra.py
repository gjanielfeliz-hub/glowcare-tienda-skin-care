"""Demostración local: una línea por pedido y una instancia compartida."""
from threading import Event, Lock
from semana_iii.GlowCare_Pagos_Strategy import EstadoPago, crear_modulo


class Compras:
    def __init__(self, stock, pasarela):
        self.stock = dict(stock)
        self.pagos = crear_modulo(pasarela)
        self.pedidos = {}
        self.lock = Lock()
        self.en_proceso = {}

    def comprar(self, pedido, producto, cantidad, solicitud):
        if not pedido or not pedido.strip() or type(cantidad) is not int or cantidad < 1:
            return "DATOS_INVALIDOS"
        datos = (producto, cantidad, solicitud)
        with self.lock:
            # Solo se protege la consulta y actualización del estado compartido.
            if pedido in self.pedidos:
                originales, estado = self.pedidos[pedido]
                if datos != originales:
                    return "PEDIDO_EN_CONFLICTO"
                espera = self.en_proceso.get(pedido)
                if espera is None:
                    return estado
                nuevo = False
            else:
                if self.stock.get(producto, 0) < cantidad:
                    return "SIN_DISPONIBILIDAD"
                self.stock[producto] -= cantidad
                self.pedidos[pedido] = (datos, "POR_VERIFICAR")
                espera = self.en_proceso[pedido] = Event()
                nuevo = True

        if not nuevo:
            # El mismo pedido espera su resultado; nunca inicia otro cobro.
            espera.wait()
            with self.lock:
                return self.pedidos[pedido][1]

        try:
            # Los pedidos independientes pueden autorizar pagos a la vez.
            pago = self.pagos.procesar("tarjeta", solicitud)
            with self.lock:
                if pago.estado == EstadoPago.ERROR_AUTORIZACION:
                    return "POR_VERIFICAR"
                if not pago.permite_confirmar_compra:
                    self.stock[producto] += cantidad
                estado = pago.estado.name
                self.pedidos[pedido] = (datos, estado)
                return estado
        finally:
            # Incluso ante una excepción inesperada, se despierta al reintento.
            # Si no se obtuvo un resultado, la reserva queda POR_VERIFICAR.
            with self.lock:
                self.en_proceso.pop(pedido)
                espera.set()
