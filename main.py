from flask import Flask, render_template, request, redirect, url_for
from utils import calcular_valor, conectar
from rotas.atletas import atletas_bp
from rotas.pagamentos import pagamentos_bp


app = Flask(__name__)
app.register_blueprint(atletas_bp)
app.register_blueprint(pagamentos_bp)
    

if __name__ == '__main__':
    app.run(debug=True)
