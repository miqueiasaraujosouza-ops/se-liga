import os
from flask import Flask, render_template, request, redirect, url_for, flash, abort
from flask_login import (LoginManager, login_user, logout_user,
                         login_required, current_user)
from werkzeug.security import generate_password_hash, check_password_hash

from models import db, Usuario, Cliente, Produto, Venda, ItemVenda
from validators import (limpar_digitos, validar_cpf, validar_email,
                        validar_telefone, senha_forte)

# ------------------------------------------------------------------ #
#  Configuração                                                      #
# ------------------------------------------------------------------ #
app = Flask(__name__)
app.config['SECRET_KEY'] = os.environ.get('SECRET_KEY', 'troque-esta-chave-em-producao-12345')

basedir = os.path.abspath(os.path.dirname(__file__))
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///' + os.path.join(basedir, 'sgc.db')
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
app.config['WTF_CSRF_ENABLED'] = False

db.init_app(app)

login_manager = LoginManager(app)
login_manager.login_view = 'login'
login_manager.login_message = 'Faça login para acessar esta página.'
login_manager.login_message_category = 'warning'


@login_manager.user_loader
def load_user(user_id):
    return db.session.get(Usuario, int(user_id))


# ------------------------------------------------------------------ #
#  AUTH                                                              #
# ------------------------------------------------------------------ #
@app.route('/')
def index():
    return redirect(url_for('dashboard') if current_user.is_authenticated
                    else url_for('login'))


@app.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        email = request.form.get('email', '').strip().lower()
        senha = request.form.get('senha', '')

        if not email or not senha:
            flash('Preencha e-mail e senha.', 'danger')
            return render_template('login.html')

        user = Usuario.query.filter_by(email=email).first()
        if user and check_password_hash(user.senha_hash, senha):
            login_user(user)
            return redirect(url_for('dashboard'))

        flash('E-mail ou senha inválidos.', 'danger')

    return render_template('login.html')


@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logout realizado com sucesso.', 'info')
    return redirect(url_for('login'))


@app.route('/cadastro', methods=['GET', 'POST'])
def cadastro():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard'))

    if request.method == 'POST':
        nome = request.form.get('nome', '').strip()
        email = request.form.get('email', '').strip().lower()
        senha = request.form.get('senha', '')
        cpf = limpar_digitos(request.form.get('cpf', ''))

        if not all([nome, email, senha, cpf]):
            flash('Todos os campos são obrigatórios.', 'danger')
        elif not senha_forte(senha):
            flash('Senha fraca. Use ≥8 caracteres com maiúscula, '
                  'minúscula, número e símbolo.', 'danger')
        elif not validar_email(email):
            flash('E-mail em formato inválido.', 'danger')
        elif not validar_cpf(cpf):
            flash('CPF inválido (dígitos verificadores não conferem).', 'danger')
        elif Usuario.query.filter_by(email=email).first():
            flash('E-mail já cadastrado.', 'danger')
        elif Usuario.query.filter_by(cpf=cpf).first():
            flash('CPF já cadastrado.', 'danger')
        else:
            novo = Usuario(
                nome=nome, email=email, cpf=cpf,
                senha_hash=generate_password_hash(senha),
                perfil='user'
            )
            db.session.add(novo)
            db.session.commit()
            flash('Usuário cadastrado! Faça login.', 'success')
            return redirect(url_for('login'))

    return render_template('cadastro.html')


@app.route('/dashboard')
@login_required
def dashboard():
    faturamento = (db.session.query(db.func.coalesce(db.func.sum(Venda.total), 0))
                   .filter(Venda.status == 'concluida').scalar())
    return render_template(
        'dashboard.html',
        total_clientes=Cliente.query.count(),
        total_produtos=Produto.query.count(),
        total_vendas=Venda.query.count(),
        faturamento=faturamento,
    )


# ------------------------------------------------------------------ #
#  CLIENTES — CRUD                                                   #
# ------------------------------------------------------------------ #
@app.route('/clientes')
@login_required
def clientes_lista():
    busca = request.args.get('q', '').strip()
    query = Cliente.query
    if busca:
        query = query.filter(Cliente.nome.ilike(f'%{busca}%'))
    clientes = query.order_by(Cliente.id.desc()).all()
    return render_template('clientes/lista.html', clientes=clientes, busca=busca)


@app.route('/clientes/novo', methods=['GET', 'POST'])
@login_required
def cliente_novo():
    if request.method == 'POST':
        dados = _coletar_cliente()
        erro = _validar_cliente(dados, None)
        if erro:
            flash(erro, 'danger')
        else:
            c = Cliente(**dados, usuario_id=current_user.id)
            db.session.add(c)
            db.session.commit()
            flash('Cliente cadastrado com sucesso!', 'success')
            return redirect(url_for('clientes_lista'))
    return render_template('clientes/form.html', cliente=None)


@app.route('/clientes/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def cliente_editar(id):
    cliente = db.session.get(Cliente, id) or abort(404)
    if request.method == 'POST':
        dados = _coletar_cliente()
        erro = _validar_cliente(dados, id)
        if erro:
            flash(erro, 'danger')
        else:
            for k, v in dados.items():
                setattr(cliente, k, v)
            db.session.commit()
            flash('Cliente atualizado com sucesso!', 'success')
            return redirect(url_for('clientes_lista'))
    return render_template('clientes/form.html', cliente=cliente)


@app.route('/clientes/<int:id>/excluir', methods=['POST'])
@login_required
def cliente_excluir(id):
    cliente = db.session.get(Cliente, id) or abort(404)
    if cliente.vendas:
        flash('Não é possível excluir: cliente possui vendas registradas.', 'warning')
        return redirect(url_for('clientes_lista'))
    db.session.delete(cliente)
    db.session.commit()
    flash('Cliente excluído.', 'info')
    return redirect(url_for('clientes_lista'))


def _coletar_cliente():
    return {
        'nome': request.form.get('nome', '').strip(),
        'cpf': limpar_digitos(request.form.get('cpf', '')),
        'email': request.form.get('email', '').strip().lower(),
        'telefone': limpar_digitos(request.form.get('telefone', '')),
        'endereco': request.form.get('endereco', '').strip(),
    }


def _validar_cliente(dados, id_atual):
    if not all([dados['nome'], dados['cpf'], dados['email'], dados['telefone']]):
        return 'Preencha todos os campos obrigatórios (*).'
    if not validar_cpf(dados['cpf']):
        return 'CPF inválido.'
    if not validar_email(dados['email']):
        return 'E-mail inválido.'
    if not validar_telefone(dados['telefone']):
        return 'Telefone inválido (10 ou 11 dígitos).'

    q_cpf = Cliente.query.filter_by(cpf=dados['cpf'])
    q_email = Cliente.query.filter_by(email=dados['email'])
    if id_atual is not None:
        q_cpf = q_cpf.filter(Cliente.id != id_atual)
        q_email = q_email.filter(Cliente.id != id_atual)
    if q_cpf.first():
        return 'CPF já cadastrado para outro cliente.'
    if q_email.first():
        return 'E-mail já cadastrado para outro cliente.'
    return None


# ------------------------------------------------------------------ #
#  PRODUTOS — CRUD                                                   #
# ------------------------------------------------------------------ #
@app.route('/produtos')
@login_required
def produtos_lista():
    busca = request.args.get('q', '').strip()
    query = Produto.query
    if busca:
        query = query.filter(Produto.nome.ilike(f'%{busca}%'))
    produtos = query.order_by(Produto.id.desc()).all()
    return render_template('produtos/lista.html', produtos=produtos, busca=busca)


@app.route('/produtos/novo', methods=['GET', 'POST'])
@login_required
def produto_novo():
    if request.method == 'POST':
        dados, erro = _coletar_e_validar_produto(None)
        if erro:
            flash(erro, 'danger')
        else:
            db.session.add(Produto(**dados))
            db.session.commit()
            flash('Produto cadastrado com sucesso!', 'success')
            return redirect(url_for('produtos_lista'))
    return render_template('produtos/form.html', produto=None)


@app.route('/produtos/<int:id>/editar', methods=['GET', 'POST'])
@login_required
def produto_editar(id):
    p = db.session.get(Produto, id) or abort(404)
    if request.method == 'POST':
        dados, erro = _coletar_e_validar_produto(id)
        if erro:
            flash(erro, 'danger')
        else:
            for k, v in dados.items():
                setattr(p, k, v)
            db.session.commit()
            flash('Produto atualizado com sucesso!', 'success')
            return redirect(url_for('produtos_lista'))
    return render_template('produtos/form.html', produto=p)


@app.route('/produtos/<int:id>/excluir', methods=['POST'])
@login_required
def produto_excluir(id):
    p = db.session.get(Produto, id) or abort(404)
    if p.itens_venda:
        flash('Não é possível excluir: produto possui vendas registradas.', 'warning')
        return redirect(url_for('produtos_lista'))
    db.session.delete(p)
    db.session.commit()
    flash('Produto excluído.', 'info')
    return redirect(url_for('produtos_lista'))


def _coletar_e_validar_produto(id_atual):
    nome = request.form.get('nome', '').strip()
    descricao = request.form.get('descricao', '').strip()
    codigo = request.form.get('codigo', '').strip().upper()
    preco_raw = request.form.get('preco', '').replace(',', '.').strip()
    estoque_raw = request.form.get('estoque', '').strip()

    if not all([nome, codigo, preco_raw, estoque_raw]):
        return None, 'Preencha todos os campos obrigatórios (*).'

    try:
        preco = float(preco_raw)
        estoque = int(estoque_raw)
    except ValueError:
        return None, 'Preço e estoque devem ser numéricos.'

    if preco < 0:
        return None, 'Preço não pode ser negativo.'
    if estoque < 0:
        return None, 'Estoque não pode ser negativo.'

    q = Produto.query.filter_by(codigo=codigo)
    if id_atual is not None:
        q = q.filter(Produto.id != id_atual)
    if q.first():
        return None, 'Código de produto já cadastrado.'

    return {
        'nome': nome, 'descricao': descricao,
        'preco': preco, 'estoque': estoque, 'codigo': codigo,
    }, None


# ------------------------------------------------------------------ #
#  VENDAS — CRUD                                                     #
# ------------------------------------------------------------------ #
@app.route('/vendas')
@login_required
def vendas_lista():
    busca = request.args.get('q', '').strip()
    status = request.args.get('status', '').strip()

    query = Venda.query
    if busca:
        query = query.join(Cliente).filter(Cliente.nome.ilike(f'%{busca}%'))
    if status in ('concluida', 'cancelada'):
        query = query.filter(Venda.status == status)

    vendas = query.order_by(Venda.id.desc()).all()
    return render_template('vendas/lista.html',
                           vendas=vendas, busca=busca, status=status)


@app.route('/vendas/nova', methods=['GET', 'POST'])
@login_required
def venda_nova():
    clientes = Cliente.query.order_by(Cliente.nome).all()
    produtos = Produto.query.order_by(Produto.nome).all()

    if request.method == 'POST':
        cliente_id = request.form.get('cliente_id', type=int)
        observacao = request.form.get('observacao', '').strip()

        prod_ids = request.form.getlist('produto_id')
        quantidades = request.form.getlist('quantidade')

        if not cliente_id:
            flash('Selecione um cliente.', 'danger')
            return render_template('vendas/form.html',
                                   clientes=clientes, produtos=produtos, venda=None)

        linhas = []
        for pid, qtd in zip(prod_ids, quantidades):
            if not pid:
                continue
            try:
                pid = int(pid)
                qtd = int(qtd)
            except (TypeError, ValueError):
                continue
            if qtd <= 0:
                continue
            linhas.append((pid, qtd))

        if not linhas:
            flash('Adicione ao menos um produto à venda.', 'danger')
            return render_template('vendas/form.html',
                                   clientes=clientes, produtos=produtos, venda=None)

        necessidades = {}
        for pid, qtd in linhas:
            necessidades[pid] = necessidades.get(pid, 0) + qtd

        for pid, qtd_necessaria in necessidades.items():
            produto = db.session.get(Produto, pid)
            if not produto:
                flash(f'Produto ID {pid} não encontrado.', 'danger')
                return render_template('vendas/form.html',
                                       clientes=clientes, produtos=produtos, venda=None)
            if produto.estoque < qtd_necessaria:
                flash(f'Estoque insuficiente para "{produto.nome}" '
                      f'(disponível: {produto.estoque}, necessário: {qtd_necessaria}).',
                      'danger')
                return render_template('vendas/form.html',
                                       clientes=clientes, produtos=produtos, venda=None)

        venda = Venda(cliente_id=cliente_id,
                      usuario_id=current_user.id,
                      observacao=observacao or None,
                      status='concluida')

        for pid, qtd in linhas:
            produto = db.session.get(Produto, pid)
            item = ItemVenda(produto_id=pid,
                             quantidade=qtd,
                             preco_unitario=produto.preco)
            venda.itens.append(item)
            produto.estoque -= qtd

        venda.recalcular_total()
        db.session.add(venda)
        db.session.commit()
        flash(f'Venda #{venda.id} registrada com sucesso!', 'success')
        return redirect(url_for('vendas_lista'))

    return render_template('vendas/form.html',
                           clientes=clientes, produtos=produtos, venda=None)


@app.route('/vendas/<int:id>')
@login_required
def venda_detalhe(id):
    venda = db.session.get(Venda, id) or abort(404)
    return render_template('vendas/detalhe.html', venda=venda)


@app.route('/vendas/<int:id>/cancelar', methods=['POST'])
@login_required
def venda_cancelar(id):
    venda = db.session.get(Venda, id) or abort(404)
    if venda.status == 'cancelada':
        flash('Esta venda já está cancelada.', 'warning')
        return redirect(url_for('venda_detalhe', id=id))

    for item in venda.itens:
        item.produto.estoque += item.quantidade

    venda.status = 'cancelada'
    db.session.commit()
    flash(f'Venda #{venda.id} cancelada e estoque devolvido.', 'info')
    return redirect(url_for('venda_detalhe', id=id))


@app.route('/vendas/<int:id>/excluir', methods=['POST'])
@login_required
def venda_excluir(id):
    venda = db.session.get(Venda, id) or abort(404)
    if venda.status != 'cancelada':
        for item in venda.itens:
            item.produto.estoque += item.quantidade
    db.session.delete(venda)
    db.session.commit()
    flash('Venda excluída.', 'info')
    return redirect(url_for('vendas_lista'))


# ------------------------------------------------------------------ #
#  Init                                                              #
# ------------------------------------------------------------------ #
with app.app_context():
    db.create_all()

if __name__ == '__main__':
    app.run(debug=True)
    
    
    import os
print("\n--- VERIFICANDO PASTA DE TEMPLATES ---")
caminho_vendas = os.path.join(app.template_folder, 'vendas')
if os.path.exists(caminho_vendas):
    print("A PASTA VENDAS EXISTE E CONTÉM:", os.listdir(caminho_vendas))
else:
    print("ERRO FATAL: A PASTA VENDAS NÃO EXISTE NO CAMINHO:", caminho_vendas)
print("--------------------------------------\n")