from . import reportes
from flask import render_template, request, abort

from models import Pedido, Cliente, db
from sqlalchemy import func

DIAS_SEMANA = {
    '1': 'Domingo',
    '2': 'Lunes',
    '3': 'Martes',
    '4': 'Miércoles',
    '5': 'Jueves',
    '6': 'Viernes',
    '7': 'Sábado',
}

MESES = {
    '1': 'Enero', 
    '2': 'Febrero', 
    '3': 'Marzo', 
    '4': 'Abril',
    '5': 'Mayo', 
    '6': 'Junio', 
    '7': 'Julio', 
    '8': 'Agosto',
    '9': 'Septiembre', 
    '10': 'Octubre', 
    '11': 'Noviembre', 
    '12': 'Diciembre',
}


@reportes.route('/reportes')
def reportes_index():
    dia = request.args.get('dia', '').strip()
    mes = request.args.get('mes', '').strip()

    pedidos = []
    filtro_activo = None
    filtro_nombre = None

    if dia and dia in DIAS_SEMANA:
        pedidos = ( # type: ignore
            Pedido.query
            .join(Cliente)
            .filter(func.dayofweek(Pedido.fecha) == int(dia))
            .order_by(Pedido.fecha.desc())
            .all()
        )
        filtro_activo = 'dia'
        filtro_nombre = DIAS_SEMANA[dia]
    elif mes and mes in MESES:
        pedidos = ( # type: ignore
            Pedido.query
            .join(Cliente)
            .filter(func.month(Pedido.fecha) == int(mes))
            .order_by(Pedido.fecha.desc())
            .all()
        )
        filtro_activo = 'mes'
        filtro_nombre = MESES[mes]

    return render_template(
        'reportes.html',
        pedidos=pedidos,
        filtro_activo=filtro_activo,
        filtro_nombre=filtro_nombre,
        dia=dia,
        mes=mes,
        dias_semana=DIAS_SEMANA,
        meses=MESES,
    )


@reportes.route('/reportes/pedido/<int:id_pedido>')
def reporte_detalle(id_pedido: int):
    pedido = db.session.get(Pedido, id_pedido)
    if pedido is None:
        abort(404)
    return render_template('reporte_detalle.html', pedido=pedido)
