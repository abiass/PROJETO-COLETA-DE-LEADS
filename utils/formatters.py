import re

def formatar_telefone(numero):
    # remove tudo que não for número
    numeros = re.sub(r"\D", "", numero)

    # telefone fixo (10 dígitos)
    if len(numeros) == 10:
        ddd = numeros[:2]
        parte1 = numeros[2:6]
        parte2 = numeros[6:]
        return f"({ddd}) {parte1}-{parte2}"

    # telefone celular (11 dígitos)
    elif len(numeros) == 11:
        ddd = numeros[:2]
        parte1 = numeros[2:7]
        parte2 = numeros[7:]
        return f"({ddd}) {parte1}-{parte2}"

    # inválido
    else:
        raise ValueError("Telefone inválido. Use DDD + número (10 ou 11 dígitos)")
