from flask import render_template, request, redirect, url_for, Blueprint
from utils import calcular_valor, conectar

pagamentos_bp = Blueprint('pagamentos', __name__)


@pagamentos_bp.route('/pagamentos')
def listar_pagamentos():

    mes = request.args.get('mes')
    ano = request.args.get('ano')
    categoria_id = request.args.get('categoria_id')

    sql = """SELECT pagamentos.*, atletas.nome
            FROM pagamentos 
            JOIN atletas ON pagamentos.atleta_id = atletas.id"""

    where = []
    params = []

    if mes or ano:
        parte_ano = ano or '%'
        mes_referencia = mes.zfill(2) if mes else '%'
        padrao = f'{parte_ano}-{mes_referencia}'
        where.append("pagamentos.mes_referencia LIKE ?")
        params.append(padrao)

    if categoria_id:
        where.append("atletas.categoria_id = ?")
        params.append(categoria_id)

    if where:
        sql += " WHERE " + " AND ".join(where)

    sql += " ORDER BY mes_referencia DESC"

    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute(sql, params)
    lista_pagamentos = cursor.fetchall()

    sql_total = "SELECT SUM(valor) FROM pagamentos JOIN atletas ON pagamentos.atleta_id = atletas.id"

    if where:
        sql_total += " WHERE " + " AND ".join(where)
        cursor.execute(sql_total + " AND pagamentos.status = 'pago'", params)
    else:
        cursor.execute(sql_total + " WHERE pagamentos.status = 'pago'")
    total_recebido = cursor.fetchone()[0] or 0
    
    if where:
        cursor.execute(sql_total + " AND pagamentos.status = 'pendente'", params)
    else:
        cursor.execute(sql_total + " WHERE pagamentos.status = 'pendente'")
    total_pendente = cursor.fetchone()[0] or 0

    cursor.execute("SELECT * FROM categorias")
    categorias = cursor.fetchall()

    conexao.close()

    return render_template('pagamentos.html', lista_pagamentos = lista_pagamentos, total_recebido = total_recebido, total_pendente = total_pendente, mes = mes, ano = ano, categoria_id = categoria_id, categorias = categorias)
        

@pagamentos_bp.route('/pagamentos/<int:id>/pagar', methods = ['POST'])
def marcar_pago(id):

    conexao = conectar()
    cursor = conexao.cursor()
    cursor.execute("UPDATE pagamentos SET status = 'pago' WHERE id = ?", (id,))
    categoria_id = request.form.get('categoria_id')
    mes = request.form.get('mes')
    ano = request.form.get('ano')
    conexao.commit()
    conexao.close()

    return redirect(url_for('pagamentos.listar_pagamentos', categoria_id = categoria_id, ano = ano, mes = mes))

@pagamentos_bp.route('/pagamentos/gerar', methods = ['POST'])
def gerar_cobranca():
    conexao = conectar()
    cursor = conexao.cursor()


    mes = request.form['mes']
    ano = request.form['ano']
    mes_referencia = f'{ano}-{mes.zfill(2)}'

    cursor.execute("SELECT * FROM atletas WHERE status = 'ativo' AND bolsa = 0")
    atletas = cursor.fetchall()

    for atleta in atletas:
        cursor.execute("""SELECT * FROM relacao_atletas 
                        WHERE atleta_id = ? """, (atleta['id'],))
        modalidades = cursor.fetchall()
        num_modalidades = len(modalidades)

        valor = calcular_valor(atleta['bolsa'], num_modalidades, atleta['desconto']) 

        cursor.execute("""SELECT id FROM pagamentos
                        WHERE atleta_id = ? AND mes_referencia = ? AND tipo = 'mensalidade' """, (atleta['id'], mes_referencia))
        ja_existe = cursor.fetchone()

        if not ja_existe:
            cursor.execute("""INSERT INTO pagamentos 
                            (atleta_id, mes_referencia, tipo, valor, status )
                            VALUES (?, ?, ?, ? ,? )""",
                            (atleta['id'], mes_referencia, 'mensalidade', valor, 'pendente'))

    conexao.commit()
    conexao.close()

    return redirect(url_for('pagamentos.listar_pagamentos'))  
