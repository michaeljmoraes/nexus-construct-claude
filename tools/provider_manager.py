#!/usr/bin/env python3
"""
NEXUS CONSTRUCT - LLM Provider Manager
Gerencia configurações de provedores LLM com persistência em .env
"""

import os
import sys
from pathlib import Path
from typing import Dict, List, Optional
import argparse


# Configurações de provedores
PROVIDERS = {
    "bb-claude": {
        "name": "🚀 Blackbox AI - Claude Sonnet 4.5",
        "base_url": "https://api.blackbox.ai",
        "auth_token": "sk-ZC6cIgd3e1mLNZ76vC2yEA",
        "model": "blackboxai/anthropic/claude-sonnet-4.5",
        "cost": "Gratuito",
        "performance": "Alta"
    },
    "bb-free": {
        "name": "💎 Blackbox AI - DeepSeek Chat Free",
        "base_url": "https://api.blackbox.ai",
        "auth_token": "sk-ZC6cIgd3e1mLNZ76vC2yEA",
        "model": "blackboxai/deepseek/deepseek-chat:free",
        "cost": "Gratuito e ilimitado",
        "performance": "Boa"
    },
    "native": {
        "name": "🔵 Anthropic Native - Claude 3.5 Sonnet",
        "base_url": "https://api.anthropic.com",
        "auth_token": None,  # Usa ANTHROPIC_API_KEY do .env
        "model": "claude-3-5-sonnet-latest",
        "cost": "Pago (API oficial)",
        "performance": "Máxima"
    },
    "openrouter-claude": {
        "name": "🔧 OpenRouter - Claude 3.5 Sonnet",
        "base_url": "https://openrouter.ai/api/v1",
        "auth_token": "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",
        "model": "anthropic/claude-3.5-sonnet",
        "cost": "Variável",
        "performance": "Alta"
    },
    "openrouter-gpt4": {
        "name": "🔧 OpenRouter - GPT-4 Turbo",
        "base_url": "https://openrouter.ai/api/v1",
        "auth_token": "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",
        "model": "openai/gpt-4-turbo",
        "cost": "Variável",
        "performance": "Alta"
    },
}


class ProviderManager:
    def __init__(self, env_path: Optional[Path] = None):
        if env_path is None:
            # Tenta encontrar o .env do Nexus Construct
            possible_paths = [
                Path("C:/dev/ai-projects/nexus-construct/config/.env"),
                Path(__file__).parent.parent / "config" / ".env",
                Path.cwd() / ".env"
            ]
            for path in possible_paths:
                if path.exists():
                    self.env_path = path
                    break
            else:
                self.env_path = Path.cwd() / ".env"
        else:
            self.env_path = Path(env_path)
        
    def read_env(self) -> Dict[str, str]:
        """Lê o arquivo .env"""
        env_vars = {}
        if self.env_path.exists():
            with open(self.env_path, 'r', encoding='utf-8') as f:
                for line in f:
                    line = line.strip()
                    if line and not line.startswith('#') and '=' in line:
                        key, value = line.split('=', 1)
                        env_vars[key.strip()] = value.strip()
        return env_vars
    
    def update_env(self, updates: Dict[str, str]):
        """Atualiza variáveis no .env preservando comentários e estrutura"""
        if not self.env_path.exists():
            print(f"⚠️  Arquivo .env não encontrado: {self.env_path}")
            return
        
        with open(self.env_path, 'r', encoding='utf-8') as f:
            lines = f.readlines()
        
        updated_keys = set()
        new_lines = []
        
        for line in lines:
            stripped = line.strip()
            if stripped and not stripped.startswith('#') and '=' in stripped:
                key = stripped.split('=', 1)[0].strip()
                if key in updates:
                    # Preserva comentários inline
                    comment = ""
                    if '#' in stripped:
                        value_part, comment = stripped.split('#', 1)
                        comment = f"  # {comment.strip()}"
                    new_lines.append(f"{key}={updates[key]}{comment}\n")
                    updated_keys.add(key)
                else:
                    new_lines.append(line)
            else:
                new_lines.append(line)
        
        # Adiciona novas variáveis se não existirem
        for key, value in updates.items():
            if key not in updated_keys:
                new_lines.append(f"\n{key}={value}\n")
        
        with open(self.env_path, 'w', encoding='utf-8') as f:
            f.writelines(new_lines)
    
    def set_provider(self, provider_key: str, persist: bool = True):
        """Configura um provedor"""
        if provider_key not in PROVIDERS:
            print(f"❌ Provedor desconhecido: {provider_key}")
            print(f"📋 Provedores disponíveis: {', '.join(PROVIDERS.keys())}")
            return False
        
        provider = PROVIDERS[provider_key]
        
        # Configura variáveis de ambiente da sessão
        os.environ['ANTHROPIC_BASE_URL'] = provider['base_url']
        os.environ['ANTHROPIC_MODEL'] = provider['model']
        
        if provider['auth_token']:
            os.environ['ANTHROPIC_AUTH_TOKEN'] = provider['auth_token']
        
        print(f"\n✅ Provedor configurado: {provider['name']}")
        print(f"   Base URL: {provider['base_url']}")
        print(f"   Model: {provider['model']}")
        print(f"   💰 Custo: {provider['cost']}")
        print(f"   ⚡ Performance: {provider['performance']}")
        
        # Persiste no .env se solicitado
        if persist:
            updates = {
                'ANTHROPIC_BASE_URL': provider['base_url'],
                'ANTHROPIC_MODEL': provider['model']
            }
            if provider['auth_token']:
                updates['ANTHROPIC_AUTH_TOKEN'] = provider['auth_token']
            
            self.update_env(updates)
            print(f"   💾 Salvo em: {self.env_path}")
        
        return True
    
    def show_current(self):
        """Mostra configuração atual"""
        env_vars = self.read_env()
        
        print("\n╔════════════════════════════════════════════════════════════╗")
        print("║         CONFIGURAÇÃO ATUAL                                ║")
        print("╚════════════════════════════════════════════════════════════╝\n")
        
        base_url = env_vars.get('ANTHROPIC_BASE_URL', 'Não configurado')
        model = env_vars.get('ANTHROPIC_MODEL', 'Não configurado')
        
        print(f"  Base URL: {base_url}")
        print(f"  Model:    {model}")
        print(f"  Arquivo:  {self.env_path}")
        
        # Identifica o provedor atual
        for key, provider in PROVIDERS.items():
            if provider['base_url'] == base_url and provider['model'] == model:
                print(f"\n  📌 Provedor ativo: {provider['name']}")
                break
        print()
    
    def list_providers(self):
        """Lista todos os provedores disponíveis"""
        print("\n╔════════════════════════════════════════════════════════════╗")
        print("║         PROVEDORES DISPONÍVEIS                            ║")
        print("╚════════════════════════════════════════════════════════════╝\n")
        
        for key, provider in PROVIDERS.items():
            print(f"  {key:20} → {provider['name']}")
            print(f"  {'':20}   💰 {provider['cost']} | ⚡ {provider['performance']}")
        print()


def main():
    parser = argparse.ArgumentParser(
        description='Nexus Construct - LLM Provider Manager',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemplos:
  %(prog)s list                    # Lista provedores disponíveis
  %(prog)s current                 # Mostra configuração atual
  %(prog)s set bb-claude           # Configura Blackbox Claude (padrão)
  %(prog)s set native --no-persist # Configura Anthropic nativo (só sessão)
        """
    )
    
    parser.add_argument(
        'action',
        choices=['list', 'current', 'set'],
        help='Ação a executar'
    )
    parser.add_argument(
        'provider',
        nargs='?',
        help='Provedor a configurar (para action=set)'
    )
    parser.add_argument(
        '--no-persist',
        action='store_true',
        help='Não salva no .env (apenas sessão atual)'
    )
    parser.add_argument(
        '--env-path',
        type=Path,
        help='Caminho customizado para o .env'
    )
    
    args = parser.parse_args()
    
    manager = ProviderManager(args.env_path)
    
    if args.action == 'list':
        manager.list_providers()
    
    elif args.action == 'current':
        manager.show_current()
    
    elif args.action == 'set':
        if not args.provider:
            print("❌ Erro: especifique um provedor")
            print("💡 Use: python provider_manager.py list")
            sys.exit(1)
        
        success = manager.set_provider(
            args.provider,
            persist=not args.no_persist
        )
        
        if not success:
            sys.exit(1)


if __name__ == "__main__":
    main()
