#!/usr/bin/env python
"""Complete test of calculator program after fixes."""

import subprocess
import time
import sys
import json
import requests

def run_cmd(cmd):
    """Run shell command and return output."""
    result = subprocess.run(cmd, capture_output=True, text=True, shell=True)
    return result.stdout.strip(), result.returncode

def check_container():
    """Check calculator container status."""
    output, _ = run_cmd('docker ps --filter "name=calculadora" --format "{{.Names}},{{.Status}}"')
    return output

def wait_for_health(timeout_sec=30):
    """Wait for calculator health endpoint to respond."""
    start = time.time()
    while time.time() - start < timeout_sec:
        try:
            resp = requests.get("http://localhost:8201/health", timeout=5)
            if resp.status_code == 200:
                return resp.json()
        except:
            pass
        time.sleep(2)
    return None

def send_mission():
    """Send test mission to calculator."""
    payload = {"descricao": "calcule 42 + 58 e diga o resultado"}
    resp = requests.post(
        "http://localhost:8201/missao",
        json=payload,
        timeout=60
    )
    return resp.json() if resp.status_code == 200 else None

print("=" * 60)
print("TESTE COMPLETO - PROGRAMA CALCULADORA CORRIGIDO")
print("=" * 60)

print("\n[1] Status do container:")
status = check_container()
print(f"    {status}")

print("\n[2] Aguardando calculadora ficar saudável (max 30s)...")
health = wait_for_health(timeout_sec=30)
if health:
    print(f"    ✅ Saúde OK: {json.dumps(health, indent=6)}")
else:
    print("    ❌ Timeout - calculadora não respondeu")
    sys.exit(1)

print("\n[3] Enviando missão de teste...")
result = send_mission()
if result:
    print(f"    ✅ Missão executada!")
    print(f"    - Status: {result.get('status')}")
    print(f"    - Pipeline: {result.get('pipeline')}")
    print(f"    - Ciclos: {result.get('ciclos_consumidos')}")
    print(f"    - Tokens: {result.get('tokens_cpf')}")
    print(f"    - NeuroAgentes ativos: {result.get('neuro_ativos')}")
    print(f"\n    Resposta do agente:")
    resposta = result.get('resposta', 'N/A')
    print(f"    {resposta[:200]}...")
else:
    print("    ❌ Falha na missão")
    sys.exit(1)

print("\n" + "=" * 60)
print("✅ TODOS OS TESTES PASSOU!")
print("=" * 60)
