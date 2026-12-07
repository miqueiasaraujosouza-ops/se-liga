"""
Rode UMA VEZ para criar o banco e o usuário administrador.
    python init_db.py
Login: admin@sgc.com
Senha: Admin@123
"""
from app import app
from models import db, Usuario
from werkzeug.security import generate_password_hash
from validators import validar_cpf

with app.app_context():
    db.create_all()

    if not Usuario.query.filter_by(email='admin@sgc.com').first():
        admin = Usuario(
            nome='Administrador',
            email='admin@sgc.com',
            cpf='52998224725',        # CPF matematicamente válido
            senha_hash=generate_password_hash('Admin@123'),
            perfil='admin'
        )
        assert validar_cpf(admin.cpf), 'CPF do admin inválido!'
        db.session.add(admin)
        db.session.commit()
        print('✅ Admin criado: admin@sgc.com / Admin@123')
    else:
        print('ℹ️  Admin já existe.')

    print('✅ Banco pronto em sgc.db')