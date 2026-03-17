from . import ventas
from datetime import datetime
import json
import tempfile
import uuid
from pathlib import Path
from typing import TypedDict, cast

from flask import flash, redirect, render_template, session, url_for, request
from sqlalchemy import func

from forms import ClienteForm, PizzaForm
from models import Cliente, DetallePedido, Pedido, Pizza, db


BASE_PRICES = {
    "chica": 40.0,
    "mediana": 80.0,
    "grande": 120.0,
}

INGREDIENT_NAMES = {
    "jamon": "Jamon",
    "pina": "Pina",
    "champinones": "Champinones",
}


class CartItem(TypedDict):
    tamano: str
    ingredientes: list[str]
    cantidad: int
    precio_unitario: float
    subtotal: float


CART_FILE_PREFIX = "examen_pizzas_cart_"


def _normalize_cliente_data(form: ClienteForm) -> dict[str, str]:
    nombre = (form.nombre.data or "").strip()
    direccion = (form.direccion.data or "").strip()
    telefono = (form.telefono.data or "").strip()
    return {
        "nombre": nombre,
        "direccion": direccion,
        "telefono": telefono,
        "fecha_pedido": form.fecha_pedido.data.isoformat() if form.fecha_pedido.data else "",
    }


def _build_cart_item(form: PizzaForm) -> CartItem:
    size = str(form.tamano.data)
    ingredients = [str(value) for value in (form.ingredientes.data or [])]
    quantity = int(form.cantidad.data or 0)

    unit_price = BASE_PRICES[size] + (len(ingredients) * 10)
    subtotal = unit_price * quantity

    return {
        "tamano": size,
        "ingredientes": ingredients,
        "cantidad": quantity,
        "precio_unitario": unit_price,
        "subtotal": subtotal,
    }


def _format_tamano(size: str) -> str:
    labels = {
        "chica": "Chica",
        "mediana": "Mediana",
        "grande": "Grande",
    }
    return labels.get(size, size.title())


def _cart_total(cart_items: list[CartItem]) -> float:
    return sum(item["subtotal"] for item in cart_items)


def _get_cart_file_path() -> Path:
    token = session.get("cart_file_token")
    if not isinstance(token, str) or not token:
        token = uuid.uuid4().hex
        session["cart_file_token"] = token
    return Path(tempfile.gettempdir()) / f"{CART_FILE_PREFIX}{token}.json"


def _save_cart_to_file(cart: list[CartItem]) -> None:
    file_path = _get_cart_file_path()
    file_path.write_text(json.dumps(cart, ensure_ascii=True), encoding="utf-8")


def _clear_cart_file() -> None:
    file_path = _get_cart_file_path()
    if file_path.exists():
        file_path.unlink()


def _to_int(value: object, default: int = 0) -> int:
    if isinstance(value, bool):
        return int(value)
    if isinstance(value, int):
        return value
    if isinstance(value, float):
        return int(value)
    if isinstance(value, str):
        try:
            return int(value)
        except ValueError:
            return default
    try:
        return int(str(value))
    except (TypeError, ValueError):
        return default


def _to_float(value: object, default: float = 0.0) -> float:
    if isinstance(value, bool):
        return float(value)
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        try:
            return float(value)
        except ValueError:
            return default
    try:
        return float(str(value))
    except (TypeError, ValueError):
        return default


def _get_cart_from_session() -> list[CartItem]:
    file_path = _get_cart_file_path()
    if not file_path.exists():
        return []

    try:
        raw_cart = json.loads(file_path.read_text(encoding="utf-8"))
    except (json.JSONDecodeError, OSError):
        return []

    if not isinstance(raw_cart, list):
        return []

    normalized: list[CartItem] = []
    raw_cart_list = cast(list[object], raw_cart)
    for raw_item in raw_cart_list:
        if not isinstance(raw_item, dict):
            continue

        raw_item_dict = cast(dict[str, object], raw_item)

        size = str(raw_item_dict.get("tamano", ""))
        if size not in BASE_PRICES:
            continue

        ingredientes_raw = raw_item_dict.get("ingredientes", [])
        if not isinstance(ingredientes_raw, list):
            continue

        ingredientes_list = cast(list[object], ingredientes_raw)
        ingredientes = [str(value) for value in ingredientes_list]
        cantidad = _to_int(raw_item_dict.get("cantidad", 0))
        precio_unitario = _to_float(raw_item_dict.get("precio_unitario", 0.0))
        subtotal = _to_float(raw_item_dict.get("subtotal", 0.0))

        normalized.append(
            {
                "tamano": size,
                "ingredientes": ingredientes,
                "cantidad": cantidad,
                "precio_unitario": precio_unitario,
                "subtotal": subtotal,
            }
        )

    return normalized


def _get_cliente_from_session() -> dict[str, str] | None:
    raw_cliente: object = session.get("cliente_draft")
    if not isinstance(raw_cliente, dict):
        return None

    raw_cliente_dict = cast(dict[str, object], raw_cliente)

    nombre = str(raw_cliente_dict.get("nombre", "")).strip()
    direccion = str(raw_cliente_dict.get("direccion", "")).strip()
    telefono = str(raw_cliente_dict.get("telefono", "")).strip()

    fecha_pedido = str(raw_cliente_dict.get("fecha_pedido", "")).strip()

    if not nombre or not direccion or not telefono or not fecha_pedido:
        return None

    return {
        "nombre": nombre,
        "direccion": direccion,
        "telefono": telefono,
        "fecha_pedido": fecha_pedido,
    }


def _get_fecha_pedido_as_datetime(fecha_pedido: str) -> datetime | None:
    try:
        return datetime.strptime(fecha_pedido, "%Y-%m-%d")
    except ValueError:
        return None


def _daily_sales():
    today = datetime.now().date()
    sales = (
        db.session.query(Cliente.nombre, Pedido.total)
        .join(Pedido, Pedido.id_cliente == Cliente.id_cliente)
        .filter(func.date(Pedido.fecha) == today)
        .order_by(Pedido.fecha.desc())
        .all()
    )
    total_today = sum(sale.total for sale in sales)
    return sales, total_today

@ventas.route('/ventas', methods=['GET', 'POST'])
def ventas_index():
    cliente_form = ClienteForm(prefix="cliente")
    pizza_form = PizzaForm(prefix="pizza")

    cart = _get_cart_from_session()
    cliente_data = _get_cliente_from_session()

    if cliente_data and not pizza_form.submit_pizza.data:
        cliente_form.nombre.data = cliente_data.get("nombre", "")
        cliente_form.direccion.data = cliente_data.get("direccion", "")
        cliente_form.telefono.data = cliente_data.get("telefono", "")
        fecha_str = cliente_data.get("fecha_pedido", "")
        fecha_dt = _get_fecha_pedido_as_datetime(fecha_str)
        if fecha_dt:
            cliente_form.fecha_pedido.data = fecha_dt.date()

    if pizza_form.submit_pizza.data and pizza_form.validate():
        session["cliente_draft"] = _normalize_cliente_data(cliente_form)
        item = _build_cart_item(pizza_form)
        cart.append(item)
        _save_cart_to_file(cart)
        flash("Pizza agregada al carrito.", "success")
        return redirect(url_for("ventas.ventas_index"))

    sales, total_today = _daily_sales()
    cart_total = _cart_total(cart)

    return render_template(
        "ventas.html",
        cliente_form=cliente_form,
        pizza_form=pizza_form,
        cart=cart,
        cart_total=cart_total,
        sales=sales,
        total_today=total_today,
        format_tamano=_format_tamano,
        ingredient_labels=INGREDIENT_NAMES,
    )


@ventas.route('/ventas/eliminar-item', methods=['POST'])
def eliminar_item():
    cart = _get_cart_from_session()
    try:
        index = int(request.form.get("item_index", -1))
    except (TypeError, ValueError):
        flash("Indice de elemento invalido.", "error")
        return redirect(url_for("ventas.ventas_index"))

    if index < 0 or index >= len(cart):
        flash("El elemento seleccionado no existe.", "error")
        return redirect(url_for("ventas.ventas_index"))

    cart.pop(index)
    _save_cart_to_file(cart)
    flash("Elemento eliminado del carrito.", "success")
    return redirect(url_for("ventas.ventas_index"))


@ventas.route('/ventas/finalizar', methods=['POST'])
def finalizar_venta():
    cliente_form = ClienteForm(prefix="cliente")
    cliente_data = _normalize_cliente_data(cliente_form) if cliente_form.validate() else _get_cliente_from_session()
    cart = _get_cart_from_session()

    if not cliente_data:
        flash("Primero captura los datos del cliente.", "error")
        return redirect(url_for("ventas.ventas_index"))

    if not cart:
        flash("El carrito esta vacio.", "error")
        return redirect(url_for("ventas.ventas_index"))

    fecha_pedido = _get_fecha_pedido_as_datetime(cliente_data["fecha_pedido"])
    if not fecha_pedido:
        flash("La fecha del pedido no es valida.", "error")
        return redirect(url_for("ventas.ventas_index"))

    cliente_validator = ClienteForm(meta={"csrf": False}, data={
        "nombre": cliente_data["nombre"],
        "direccion": cliente_data["direccion"],
        "telefono": cliente_data["telefono"],
        "fecha_pedido": fecha_pedido.date(),
    })
    if not cliente_validator.validate():
        flash("Completa correctamente los datos del cliente antes de finalizar.", "error")
        return redirect(url_for("ventas.ventas_index"))

    total = _cart_total(cart)

    try:
        cliente = Cliente()
        cliente.nombre = cliente_data["nombre"]
        cliente.direccion = cliente_data["direccion"]
        cliente.telefono = cliente_data["telefono"]
        db.session.add(cliente)
        db.session.flush()

        pedido = Pedido()
        pedido.id_cliente = cliente.id_cliente
        pedido.fecha = fecha_pedido
        pedido.total = total
        db.session.add(pedido)
        db.session.flush()

        for item in cart:
            pizza = Pizza()
            pizza.tamano = _format_tamano(item["tamano"])
            pizza.ingredientes = ", ".join(
                INGREDIENT_NAMES.get(code, code) for code in item["ingredientes"]
            )
            pizza.precio = item["precio_unitario"]
            db.session.add(pizza)
            db.session.flush()

            detalle = DetallePedido()
            detalle.id_pedido = pedido.id_pedido
            detalle.id_pizza = pizza.id_pizza
            detalle.cantidad = item["cantidad"]
            detalle.subtotal = item["subtotal"]
            db.session.add(detalle)

        db.session.commit()
    except Exception as e:
        db.session.rollback()
        print(f"Error al guardar la venta: {e}")
        flash("Ocurrio un error al guardar la venta.", "error")
        return redirect(url_for("ventas.ventas_index"))

    _clear_cart_file()
    session.pop("cliente_draft", None)
    session.pop("cart_file_token", None)
    flash("Venta registrada correctamente.", "success")
    return redirect(url_for("ventas.ventas_index"))