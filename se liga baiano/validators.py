import re


def limpar_digitos(valor: str) -> str:
    return re.sub(r'\D', '', valor or '')


def validar_cpf(cpf: str) -> bool:
    """Valida CPF matematicamente (dígitos verificadores)."""
    cpf = limpar_digitos(cpf)
    if len(cpf) != 11:
        return False
    if cpf == cpf[0] * 11:          # 111.111.111-11, etc.
        return False
    # Primeiro dígito verificador
    soma = sum(int(cpf[i]) * (10 - i) for i in range(9))
    resto = (soma * 10) % 11
    if resto == 10:
        resto = 0
    if resto != int(cpf[9]):
        return False
    # Segundo dígito verificador
    soma = sum(int(cpf[i]) * (11 - i) for i in range(10))
    resto = (soma * 10) % 11
    if resto == 10:
        resto = 0
    return resto == int(cpf[10])


def validar_email(email: str) -> bool:
    pattern = r'^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$'
    return bool(re.match(pattern, email or ''))


def validar_telefone(tel: str) -> bool:
    tel = limpar_digitos(tel)
    return len(tel) in (10, 11)


def senha_forte(senha: str) -> bool:
    """Mín. 8 caracteres: maiúscula + minúscula + número + símbolo."""
    if not senha or len(senha) < 8:
        return False
    return all([
        re.search(r'[A-Z]', senha),
        re.search(r'[a-z]', senha),
        re.search(r'\d', senha),
        re.search(r'[^A-Za-z0-9]', senha),
    ])