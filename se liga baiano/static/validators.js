/* ============================================================
   SGC — Validações e máscaras no Front-end
   ============================================================ */

function mascaraCPF(input) {
    let v = input.value.replace(/\D/g, '').slice(0, 11);
    v = v.replace(/(\d{3})(\d)/, '$1.$2')
        .replace(/(\d{3})(\d)/, '$1.$2')
        .replace(/(\d{3})(\d{1,2})$/, '$1-$2');
    input.value = v;
}

function mascaraTelefone(input) {
    let v = input.value.replace(/\D/g, '').slice(0, 11);
    if (v.length > 10) {
        v = v.replace(/(\d{2})(\d{5})(\d{4})/, '($1) $2-$3');
    } else if (v.length > 6) {
        v = v.replace(/(\d{2})(\d{4})(\d{0,4})/, '($1) $2-$3');
    } else if (v.length > 2) {
        v = v.replace(/(\d{2})(\d{0,5})/, '($1) $2');
    }
    input.value = v;
}

function validarCPF(cpf) {
    cpf = (cpf || '').replace(/\D/g, '');
    if (cpf.length !== 11 || /^(\d)\1{10}$/.test(cpf)) return false;
    let soma = 0;
    for (let i = 0; i < 9; i++) soma += parseInt(cpf[i]) * (10 - i);
    let d1 = (soma * 10) % 11;
    if (d1 === 10) d1 = 0;
    if (d1 !== parseInt(cpf[9])) return false;
    soma = 0;
    for (let i = 0; i < 10; i++) soma += parseInt(cpf[i]) * (11 - i);
    let d2 = (soma * 10) % 11;
    if (d2 === 10) d2 = 0;
    return d2 === parseInt(cpf[10]);
}

function validarEmail(email) {
    return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test((email || '').trim());
}

function validarSenhaForte(senha) {
    return senha.length >= 8 &&
        /[A-Z]/.test(senha) &&
        /[a-z]/.test(senha) &&
        /\d/.test(senha) &&
        /[^A-Za-z0-9]/.test(senha);
}

function validarTelefone(tel) {
    const digits = (tel || '').replace(/\D/g, '');
    return digits.length === 10 || digits.length === 11;
}

function mostrarForcaSenha() {
    const campo = document.getElementById('senha');
    const el = document.getElementById('forcaSenha');
    if (!campo || !el) return;

    const s = campo.value;
    if (s.length === 0) {
        el.className = 'form-text text-muted';
        el.textContent = 'Mín. 8 caracteres com maiúscula, minúscula, número e símbolo.';
        return;
    }
    if (validarSenhaForte(s)) {
        el.className = 'form-text text-success fw-bold';
        el.textContent = '✅ Senha forte';
    } else {
        el.className = 'form-text text-danger';
        el.textContent = '❌ Fraca: mín. 8 c/ maiúscula, minúscula, número e símbolo';
    }
}

function validarLogin() {
    const email = document.getElementById('login_email').value;
    const senha = document.getElementById('login_senha').value;
    if (!email || !senha) { alert('Preencha e-mail e senha.'); return false; }
    if (!validarEmail(email)) { alert('E-mail em formato inválido.'); return false; }
    return true;
}

function validarCadastro() {
    const nome = document.getElementById('nome').value.trim();
    const cpf = document.getElementById('cpf').value;
    const email = document.getElementById('email').value;
    const senha = document.getElementById('senha').value;
    if (!nome || !cpf || !email || !senha) {
        alert('Preencha todos os campos obrigatórios.'); return false;
    }
    if (!validarCPF(cpf)) { alert('CPF inválido.'); return false; }
    if (!validarEmail(email)) { alert('E-mail em formato inválido.'); return false; }
    if (!validarSenhaForte(senha)) {
        alert('Senha fraca: use ≥8 caracteres, maiúscula, minúscula, número e símbolo.');
        return false;
    }
    return true;
}

function validarFormCliente() {
    const nome = document.getElementById('nome').value.trim();
    const cpf = document.getElementById('cpf').value;
    const email = document.getElementById('email').value;
    const tel = document.getElementById('telefone').value;
    if (!nome) { alert('Informe o nome do cliente.'); return false; }
    if (!validarCPF(cpf)) { alert('CPF inválido.'); return false; }
    if (!validarEmail(email)) { alert('E-mail inválido.'); return false; }
    if (!validarTelefone(tel)) { alert('Telefone inválido (10 ou 11 dígitos).'); return false; }
    return true;
}

function validarFormProduto() {
    const nome = document.getElementById('p_nome').value.trim();
    const codigo = document.getElementById('p_codigo').value.trim();
    const preco = parseFloat(document.getElementById('p_preco').value);
    const estoque = parseInt(document.getElementById('p_estoque').value, 10);
    if (!nome || !codigo) { alert('Preencha nome e código do produto.'); return false; }
    if (isNaN(preco) || preco < 0) { alert('Preço inválido.'); return false; }
    if (isNaN(estoque) || estoque < 0) { alert('Estoque inválido.'); return false; }
    return true;
}