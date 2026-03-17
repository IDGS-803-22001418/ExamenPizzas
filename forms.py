from flask_wtf import FlaskForm  # type: ignore[import-untyped]
from wtforms.fields import Field
from wtforms import DateField, IntegerField, RadioField, SelectMultipleField, StringField, SubmitField
from wtforms.validators import DataRequired, Length, NumberRange, Regexp, ValidationError
from wtforms.widgets import CheckboxInput, ListWidget


PIZZA_SIZE_CHOICES = [
	("chica", "Chica ($40)"),
	("mediana", "Mediana ($80)"),
	("grande", "Grande ($120)"),
]

INGREDIENT_CHOICES = [
	("jamon", "Jamon"),
	("pina", "Pina"),
	("champinones", "Champinones"),
]


class ClienteForm(FlaskForm):
	nombre = StringField(
		"Nombre",
		validators=[
			DataRequired(message="El nombre es obligatorio."),
			Length(max=100, message="El nombre no puede exceder 100 caracteres."),
		],
	)
	direccion = StringField(
		"Direccion",
		validators=[
			DataRequired(message="La direccion es obligatoria."),
			Length(max=200, message="La direccion no puede exceder 200 caracteres."),
		],
	)
	telefono = StringField(
		"Telefono",
		validators=[
			DataRequired(message="El telefono es obligatorio."),
			Length(max=20, message="El telefono no puede exceder 20 caracteres."),
			Regexp(r"^[0-9+\-\s()]+$", message="Ingresa un telefono valido."),
		],
	)
	fecha_pedido = DateField(
		"Fecha del Pedido",
		format="%Y-%m-%d",
		validators=[DataRequired(message="La fecha del pedido es obligatoria.")],
		render_kw={"type": "date"},
	)


class PizzaForm(FlaskForm):
	tamano = RadioField(
		"Tamano",
		choices=PIZZA_SIZE_CHOICES,
		validators=[DataRequired(message="Selecciona el tamano de pizza.")],
	)
	ingredientes = SelectMultipleField(
		"Ingredientes",
		choices=INGREDIENT_CHOICES,
		option_widget=CheckboxInput(),
		widget=ListWidget(prefix_label=False),
	)
	cantidad = IntegerField(
		"Cantidad",
		default=1,
		validators=[
			DataRequired(message="La cantidad es obligatoria."),
			NumberRange(min=1, message="La cantidad debe ser al menos 1."),
		],
	)
	submit_pizza = SubmitField("Agregar al carrito")

	def validate_ingredientes(self, field: Field) -> None:
		if not field.data:
			raise ValidationError("Debes seleccionar al menos un ingrediente.")


class FinalizarVentaForm(FlaskForm):
	submit_finalizar = SubmitField("Finalizar venta")