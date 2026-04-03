#!/usr/bin/env python3
"""
Gerador de NEXUS_FOUNDER_KEY
Cria uma chave criptograficamente segura para autenticação do sistema Nexus Construct
"""

import secrets
import string
import argparse


def generate_key(length: int = 32, prefix: str = "nexus_") -> str:
    """
    Gera uma chave segura usando caracteres alfanuméricos
    
    Args:
        length: Comprimento da chave (padrão: 32 caracteres)
        prefix: Prefixo da chave (padrão: "nexus_")
    
    Returns:
        String com a chave gerada
    """
    alphabet = string.ascii_letters + string.digits
    key = ''.join(secrets.choice(alphabet) for _ in range(length))
    return f"{prefix}{key}"


def main():
    parser = argparse.ArgumentParser(
        description='Gera NEXUS_FOUNDER_KEY criptograficamente segura'
    )
    parser.add_argument(
        '--length', '-l',
        type=int,
        default=32,
        help='Comprimento da chave (padrão: 32)'
    )
    parser.add_argument(
        '--prefix', '-p',
        type=str,
        default='nexus_',
        help='Prefixo da chave (padrão: nexus_)'
    )
    parser.add_argument(
        '--no-prefix',
        action='store_true',
        help='Gera chave sem prefixo'
    )
    parser.add_argument(
        '--count', '-c',
        type=int,
        default=1,
        help='Número de chaves a gerar (padrão: 1)'
    )
    
    args = parser.parse_args()
    
    prefix = "" if args.no_prefix else args.prefix
    
    print(f"\n🔐 Gerando {args.count} chave(s) NEXUS_FOUNDER_KEY...\n")
    
    for i in range(args.count):
        key = generate_key(length=args.length, prefix=prefix)
        if args.count > 1:
            print(f"{i+1}. {key}")
        else:
            print(f"NEXUS_FOUNDER_KEY={key}")
    
    print(f"\n✅ Chave(s) gerada(s) com sucesso!")
    print(f"📝 Adicione ao arquivo .env do projeto")
    print(f"⚠️  Mantenha essa chave segura e nunca a compartilhe\n")


if __name__ == "__main__":
    main()
