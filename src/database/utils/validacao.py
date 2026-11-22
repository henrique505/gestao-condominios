"""validacoes que rodam antes de gravar no banco

cada funcao erros_ devolve uma lista de mensagens, lista vazia quer dizer que esta tudo certo
assim a tela mostra todos os erros de uma vez
o banco tem checks de cpf e telefone como segunda barreira

cpf e telefone ficam guardados so com digitos, a formatacao so aparece na tela
"""
import io
import re
from datetime import date

from PIL import Image

# ddds que existem no brasil
DDDS_VALIDOS = {
    11, 12, 13, 14, 15, 16, 17, 18, 19, 21, 22, 24, 27, 28,
    31, 32, 33, 34, 35, 37, 38, 41, 42, 43, 44, 45, 46, 47, 48, 49,
    51, 53, 54, 55, 61, 62, 63, 64, 65, 66, 67, 68, 69,
    71, 73, 74, 75, 77, 79, 81, 82, 83, 84, 85, 86, 87, 88, 89,
    91, 92, 93, 94, 95, 96, 97, 98, 99,
}


# limpeza e formatacao
def somente_digitos(texto):
    """tira tudo que nao e numero, ex (61) 99999-0000 vira 61999990000"""
    return re.sub(r"\D", "", texto or "")


def formatar_cpf(cpf):
    d = somente_digitos(cpf)
    if len(d) != 11:
        return cpf or ""
    return f"{d[:3]}.{d[3:6]}.{d[6:9]}-{d[9:]}"


def formatar_telefone(telefone):
    d = somente_digitos(telefone)
    if len(d) == 11:
        return f"({d[:2]}) {d[2:7]}-{d[7:]}"
    if len(d) == 10:
        return f"({d[:2]}) {d[2:6]}-{d[6:]}"
    return telefone or ""


def normalizar_placa(placa):
    """deixa a placa em maiusculo e sem traco"""
    return re.sub(r"[^A-Za-z0-9]", "", placa or "").upper()


# cpf
def cpf_valido(cpf):
    """confere o tamanho e os dois digitos verificadores"""
    d = somente_digitos(cpf)
    if len(d) != 11 or d == d[0] * 11:  # 111.111.111-11 passa na conta mas nao existe
        return False
    for posicao in (9, 10):
        soma = sum(int(d[i]) * (posicao + 1 - i) for i in range(posicao))
        digito = (soma * 10 % 11) % 10
        if digito != int(d[posicao]):
            return False
    return True


def erros_cpf(cpf):
    d = somente_digitos(cpf)
    if not d:
        return ["Informe o CPF."]
    if len(d) != 11:
        return ["O CPF deve ter 11 dígitos."]
    if not cpf_valido(d):
        return ["CPF inválido (os dígitos verificadores não conferem)."]
    return []


# telefone
def montar_telefone(texto):
    """limpa o telefone digitado ou colado e valida, devolve (digitos, erros)

    aceita qualquer formato, com parenteses, espacos, traco ou ate com +55
    campo vazio devolve (none, []) que quer dizer telefone nao informado
    """
    d = somente_digitos(texto)
    if not d:
        return None, []
    if len(d) in (12, 13) and d.startswith("55"):  # tira o codigo do pais
        d = d[2:]
    if len(d) not in (10, 11):
        return None, ["O telefone deve ter DDD + número (10 dígitos para fixo ou 11 para celular)."]
    ddd, numero = d[:2], d[2:]
    erros = []
    if int(ddd) not in DDDS_VALIDOS:
        erros.append("DDD inválido.")
    if len(numero) == 9 and numero[0] != "9":
        erros.append("Celular com 9 dígitos deve começar com 9.")
    elif len(numero) == 8 and numero[0] not in "2345":
        erros.append("Telefone fixo deve começar com 2, 3, 4 ou 5.")
    return d, erros


# texto, email e datas
def erros_texto(valor, rotulo, obrigatorio=True, maximo=100):
    valor = (valor or "").strip()
    if not valor:
        return [f"Informe {rotulo}."] if obrigatorio else []
    if len(valor) > maximo:
        return [f"{rotulo.capitalize()} pode ter no máximo {maximo} caracteres."]
    return []


def erros_nome(nome):
    nome = (nome or "").strip()
    if not nome:
        return ["Informe o nome."]
    if len(nome) < 2:
        return ["O nome é muito curto."]
    if len(nome) > 100:
        return ["O nome pode ter no máximo 100 caracteres."]
    if not re.fullmatch(r"[A-Za-zÀ-ÖØ-öø-ÿ'’.\- ]+", nome):
        return ["O nome só pode ter letras, espaços, apóstrofo, ponto e hífen."]
    return []


def erros_email(email):
    """email e opcional, vazio passa"""
    email = (email or "").strip()
    if not email:
        return []
    if len(email) > 100:
        return ["O e-mail pode ter no máximo 100 caracteres."]
    if not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]{2,}", email):
        return ["E-mail inválido (exemplo: nome@dominio.com)."]
    return []


def erros_data_nascimento(data):
    if data is None:
        return ["Informe a data de nascimento."]
    hoje = date.today()
    if data > hoje:
        return ["A data de nascimento não pode estar no futuro."]
    if hoje.year - data.year > 120:
        return ["Data de nascimento inválida (mais de 120 anos)."]
    return []


# veiculo
def erros_placa(placa):
    """aceita a placa antiga (abc1234) e a mercosul (abc1d23)"""
    p = normalizar_placa(placa)
    if not p:
        return ["Informe a placa."]
    if not re.fullmatch(r"[A-Z]{3}[0-9][A-Z0-9][0-9]{2}", p):
        return ["Placa inválida (use ABC1234 ou ABC1D23)."]
    return []


def erros_ano_veiculo(ano):
    limite = date.today().year + 1
    if ano is None or not 1900 <= int(ano) <= limite:
        return [f"O ano de fabricação deve estar entre 1900 e {limite}."]
    return []


# foto (dado binario)
def erros_foto(dados, limite_bytes):
    """confere o tamanho e abre a imagem de verdade, nao confia so na extensao"""
    if not dados:
        return []
    if len(dados) > limite_bytes:
        return [f"A foto deve ter no máximo {limite_bytes // (1024 * 1024)} MB."]
    try:
        with Image.open(io.BytesIO(dados)) as imagem:
            formato = imagem.format
            imagem.verify()  # detecta arquivo corrompido ou so com o cabecalho certo
    except Exception:
        return ["O arquivo enviado não é uma imagem válida."]
    if formato not in ("PNG", "JPEG"):
        return ["A foto deve ser PNG ou JPEG."]
    return []