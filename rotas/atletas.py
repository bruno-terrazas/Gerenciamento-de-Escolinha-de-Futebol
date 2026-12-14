from flask import render_template, request, redirect, url_for, Blueprint, abort
from datetime import datetime
from utils import calcular_valor, conectar
import sqlite3

atletas_bp = Blueprint('atletas', __name__)

@atletas_bp.route('/atletas')
def listar_atletas():
    
    conexao = conectar()
    cursor = conexao.cursor()

    cursor.execute("""SELECT atletas.*, categorias.nome AS nome_categoria
                    FROM atletas
                    JOIN categorias ON atletas.categoria_id = categorias.id""")
    atletas = cursor.fetchall()
    
    conexao.close()

    return render_template('atletas.html', atletas=atletas)

@atletas_bp.route('/atletas/<int:id>')
def ficha_atleta(id):
    
    conexao = conectar()
    cursor = conexao.cursor()
    
    cursor.execute("""SELECT atletas.* , categorias.nome AS nome_categoria
                    FROM atletas
                    JOIN categorias ON atletas.categoria_id = categorias.id
                    WHERE atletas.id = ?""", (id,))
    
    atleta = cursor.fetchone()
    if atleta is None:
        conexao.close()
        abort(404)
    cursor.execute("""SELECT modalidades.nome FROM relacao_atletas
                    JOIN modalidades ON relacao_atletas.modalidade_id = modalidades.id
                    WHERE relacao_atletas.atleta_id = ?""", (id,))
    modalidades = cursor.fetchall()
    
    num_modalidades = len(modalidades)

    valor = calcular_valor(atleta['bolsa'], num_modalidades, atleta['desconto'])

    cursor.execute("""SELECT * FROM pagamentos
                    WHERE atleta_id = ?
                    ORDER BY mes_referencia DESC""", (id,))
    relatorio_pagamentos = cursor.fetchall()


    
    
    conexao.close()
    return render_template('ficha_atleta.html', atleta=atleta, modalidades = modalidades, valor = valor, relatorio_pagamentos = relatorio_pagamentos)

@atletas_bp.route('/atletas/<int:id>/alterar_status', methods = ['POST'])
def alterar_status_atleta(id):

    conexao = conectar()    
    cursor = conexao.cursor()

    cursor.execute("SELECT status FROM atletas WHERE id = ?", (id,))
    atleta = cursor.fetchone()
    if atleta is None:
        conexao.close()
        abort(404)

    novo_status = 'inativo' if atleta['status'] == 'ativo' else 'ativo'


    cursor.execute("UPDATE atletas SET  status = ? WHERE id = ?", (novo_status, id,))
    conexao.commit()
    conexao.close()
    return redirect(url_for('atletas.ficha_atleta', id=id))


@atletas_bp.route('/atletas/<int:id>/editar', methods = ['GET', 'POST'])
def editar_atleta(id):
    if request.method == 'POST':
        conexao = conectar()
        cursor = conexao.cursor()
        
        nome = request.form['nome']
        data_nascimento = request.form['data_nascimento']
        cpf_atleta = request.form['cpf_atleta']
        pai = request.form['pai']
        mae = request.form['mae']
        cpf_responsavel = request.form['cpf_responsavel']
        endereco = request.form['endereco']
        whats = request.form['whats']
        escola = request.form['escola']
        categoria_id = request.form['categoria_id']
        desconto = float(request.form.get('desconto') or '0')
        
        bolsa = 1 if request.form.get('bolsa') else 0
        equipe = 1 if request.form.get('equipe') else 0
        modalidades = request.form.getlist('modalidades')

        if not modalidades:
            conexao.close()
            return render_template('editar_atleta.html', erro="Escolha pelo menos uma modalidade!", dados=request.form, atleta_id = id, modalidades_marcadas = modalidades, campo_erro = 'modalidades')
        try:
            cursor.execute("""UPDATE atletas
                            SET nome = ?, data_nascimento = ?, cpf_atleta = ?, pai = ?, mae = ?, 
                            cpf_responsavel = ?, endereco = ?, whats = ?, escola = ?, categoria_id = ?,
                            bolsa = ?, desconto = ?, equipe = ? 
                            WHERE id = ?""", (nome, data_nascimento, cpf_atleta, pai, mae, cpf_responsavel, endereco, whats, escola, categoria_id, bolsa, desconto, equipe, id,))
        except sqlite3.IntegrityError as e :
                    if 'atletas.cpf_atleta' in str(e):
                        conexao.close()
                        return render_template('editar_atleta.html',erro = "CPF já cadastrado!",campo_erro = 'cpf_atleta', dados = request.form, modalidades_marcadas = request.form.getlist('modalidades'), atleta_id = id)
                    raise
        
        
        cursor.execute(""" DELETE FROM relacao_atletas
                        WHERE atleta_id = ?""", (id,))

        for modalidades_id in modalidades:
            cursor.execute("""INSERT INTO relacao_atletas
                            (atleta_id, modalidade_id) VALUES (?, ?)""", (id, modalidades_id))   
        conexao.commit()
        conexao.close()
        return redirect(url_for('atletas.ficha_atleta', id=id))

    else:
        conexao = conectar()
        cursor = conexao.cursor()
        cursor.execute("""SELECT atletas.*, categorias.nome AS nome_categoria
                    FROM atletas
                    JOIN categorias ON atletas.categoria_id = categorias.id
                    WHERE atletas.id = ?""", (id,))
        atleta = cursor.fetchone()
        if atleta is None:
            conexao.close()
            abort(404)

        cursor.execute("""SELECT modalidades.nome, relacao_atletas.modalidade_id FROM relacao_atletas
                        JOIN modalidades ON modalidades.id = relacao_atletas.modalidade_id
                        WHERE relacao_atletas.atleta_id = ?""", (id,))
        modalidades = cursor.fetchall()
        conexao.close()
        return render_template('editar_atleta.html', atleta=atleta, modalidades=modalidades)




@atletas_bp.route('/atletas/novo', methods = ['GET', 'POST'])
def novo_atleta():
    
    if request.method == 'POST':
        conexao = conectar()
        cursor = conexao.cursor()
        

        nome = request.form['nome']
        data_nascimento = request.form['data_nascimento']
        cpf_atleta = request.form['cpf_atleta']
        pai = request.form['pai']
        mae = request.form['mae']
        cpf_responsavel = request.form['cpf_responsavel']
        endereco = request.form['endereco']
        whats = request.form['whats']
        escola = request.form['escola']
        categoria_id = request.form['categoria_id']
        desconto = float(request.form.get('desconto') or '0')
        desconto_matricula = float(request.form.get('desconto_matricula') or '0')
        valor_matricula = max(0, 100 - desconto_matricula)
        bolsa = 1 if request.form.get('bolsa') else 0
        equipe = 1 if request.form.get('equipe') else 0
        status = 'ativo'
        modalidades = request.form.getlist('modalidades')

        if not modalidades:
            conexao.close()
            return render_template('novo_atleta.html', erro = "Escolha pelo menos uma modalidade!", dados=request.form, modalidades_marcadas = modalidades, campo_erro = 'modalidades')
        try:
            cursor.execute("""INSERT INTO atletas
                            (nome, data_nascimento, cpf_atleta, pai, mae, cpf_responsavel, endereco, whats, escola, categoria_id, bolsa, desconto, equipe, status)
                            VALUES(?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ? , ?)""",
                            (nome, data_nascimento, cpf_atleta, pai, mae, cpf_responsavel, endereco, whats, escola, categoria_id, bolsa, desconto, equipe, status))
        except sqlite3.IntegrityError as e :
            if 'atletas.cpf_atleta' in str(e):
                conexao.close()
                return render_template('novo_atleta.html',erro = "CPF já cadastrado!", campo_erro = 'cpf_atleta', dados = request.form, modalidades_marcadas = request.form.getlist('modalidades'))
            raise
         
        
        atleta_id = cursor.lastrowid
        for modalidades_id in modalidades:
            cursor.execute(""" INSERT INTO relacao_atletas
                                (atleta_id, modalidade_id) VALUES(?,?)""",
                                (atleta_id, modalidades_id))

        cursor.execute("""SELECT * FROM relacao_atletas 
                        WHERE atleta_id = ?""", (atleta_id,))
        modalidades = cursor.fetchall()
        num_modalidades = len(modalidades)

        mes_referencia = datetime.now().strftime('%Y-%m')

        valor = calcular_valor(bolsa, num_modalidades, desconto)

        if bolsa == 0:
            cursor.execute("""INSERT INTO pagamentos
                            (atleta_id, mes_referencia, tipo, valor, status)
                            VALUES(?, ?, ?, ?, ?)""",
                           (atleta_id, mes_referencia, 'mensalidade', valor, 'pendente'))
        if valor_matricula != 0:
            cursor.execute("""INSERT INTO pagamentos
                            (atleta_id, mes_referencia, tipo, valor, status)
                            VALUES(?, ?, ?, ?, ?)""",
                           (atleta_id, mes_referencia, 'matricula', valor_matricula, 'pendente'))

        conexao.commit()
        conexao.close()
        return redirect(url_for('atletas.listar_atletas'))
    else:
        return render_template('novo_atleta.html')
