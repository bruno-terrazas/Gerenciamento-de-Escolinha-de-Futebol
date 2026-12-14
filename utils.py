import os
import sqlite3

def calcular_valor(bolsa, num_modalidades, desconto):
    if bolsa == 1:
        return 0
    desconto = desconto or 0
    if num_modalidades == 2:
        return max(0, 300 - desconto)
    else:
        return max(0, 200 - desconto)

def conectar():
    endereco = os.path.abspath(__file__)
    pasta = os.path.dirname(endereco)
    caminho = os.path.join(pasta, 'banco.db')
    conexao = sqlite3.connect(caminho)
    conexao.execute("PRAGMA foreign_keys = ON")
    conexao.row_factory = sqlite3.Row
    return conexao