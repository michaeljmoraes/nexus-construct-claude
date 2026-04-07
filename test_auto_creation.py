#!/usr/bin/env python3
"""Test autonomous agent creation via Flynn."""

import asyncio
import httpx
import json
from pathlib import Path

async def test_creation():
    # First, check health
    print("🏥 Checking Flynn health...")
    async with httpx.AsyncClient(timeout=10.0) as client:
        try:
            r = await client.get("http://localhost:8090/health")
            h = r.json()
            print(f"✅ Flynn status: {h['status']}")
        except Exception as e:
            print(f"❌ Health check failed: {e}")
            return False
    
    # Now send mission
    missao = {
        "descricao": "Criar uma nova pessoa agente chamada TestadorAutonomo01, especializado em testes de criação autônoma.",
        "executar_async": False,
        "modo_operacional": "autonomo_full",
        "requested_by": "delphus",
        "owned_by": "flynn"
    }
    
    print("\n📤 Sending PESSOA agent creation mission...")
    start_time = asyncio.get_event_loop().time()
    
    try:
        async with httpx.AsyncClient(timeout=300.0) as client:
            resp = await client.post(
                "http://localhost:8090/missao",
                json=missao,
                headers={"Content-Type": "application/json"}
            )
            elapsed = asyncio.get_event_loop().time() - start_time
            
            if resp.status_code == 200:
                data = resp.json()
                print(f"✅ RESPONSE received in {elapsed:.1f}s")
                
                if "resultado" in data:
                    result = data["resultado"]
                    print(f"\n📊 Creation Result:")
                    print(f"  Status: {result.get('status')}")
                    if "criterios" in result:
                        c = result["criterios"]
                        print(f"  Arquivos gerados: {c.get('arquivos_gerados')}")
                        print(f"  Container up: {c.get('container_up')}")
                        print(f"  Health OK: {c.get('health_ok')}")
                    if "agente_nome" in result:
                        print(f"  Agente: {result['agente_nome']}")
                        print(f"  Porta: {result.get('porta')}")
                
                print(f"\n✅ SUCCESS! Pessoa agent created autonomously.")
                return True
            else:
                print(f"❌ ERROR: {resp.status_code}")
                print(f"   {resp.text}")
                return False
                
    except asyncio.TimeoutError:
        print(f"❌ TIMEOUT after {elapsed:.1f}s")
        return False
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return False

if __name__ == "__main__":
    result = asyncio.run(test_creation())
    exit(0 if result else 1)
