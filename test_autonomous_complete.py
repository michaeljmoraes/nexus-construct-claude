#!/usr/bin/env python3
"""Complete autonomous creation test with proper queuing support."""

import asyncio
import httpx
import json
from datetime import datetime

async def wait_for_mission(missao_id: str, max_wait: float = 300.0):
    """Poll for mission completion."""
    start = asyncio.get_event_loop().time()
    
    while (asyncio.get_event_loop().time() - start) < max_wait:
        async with httpx.AsyncClient(timeout=10.0) as client:
            try:
                resp = await client.get(f"http://localhost:8090/missoes/{missao_id}")
                if resp.status_code == 200:
                    data = resp.json()
                    status = data.get('status', '')
                    
                    if status not in ['enfileirada', 'em-processamento']:
                        elapsed = asyncio.get_event_loop().time() - start
                        return data, elapsed
                    
                    await asyncio.sleep(5)
            except Exception as e:
                await asyncio.sleep(5)
    
    return None, asyncio.get_event_loop().time() - start

async def test_creation(tipo: str, descricao: str, wait_secs: int = 0):
    """Test creation of either pessoa or programa."""
    print(f"\n{'='*60}")
    print(f"🎯 Testing {tipo.upper()} Creation")
    print(f"{'='*60}")
    
    if wait_secs > 0:
        print(f"⏳ Waiting {wait_secs}s before test...")
        await asyncio.sleep(wait_secs)
    
    missao = {
        "descricao": descricao,
        "executar_async": False,
        "modo_operacional": "autonomo_full",
        "requested_by": "delphus",
        "owned_by": "flynn"
    }
    
    print(f"📤 Sending {tipo} mission...")
    send_start = asyncio.get_event_loop().time()
    
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.post(
                "http://localhost:8090/missao",
                json=missao,
                headers={"Content-Type": "application/json"}
            )
            send_elapsed = asyncio.get_event_loop().time() - send_start
            
            if resp.status_code in [200, 202]:
                data = resp.json()
                missao_id = data.get('missao_id')
                status = data.get('status')
                
                print(f"✅ Enqueued: {missao_id} (status: {status})")
                
                if status == "enfileirada":
                    print(f"⏳ Waiting for mission to execute...")
                    result_data, wait_time = await wait_for_mission(missao_id, max_wait=300.0)
                    
                    if result_data:
                        print(f"✅ Mission completed in {wait_time:.1f}s total")
                        if "resultado" in result_data:
                            result = result_data["resultado"]
                            print_result(result, tipo)
                            return result
                else:
                    # Direct response
                    if "resultado" in data:
                        print(f"✅ Direct response received")
                        print_result(data["resultado"], tipo)
                        return data["resultado"]
            else:
                print(f"❌ ERROR: {resp.status_code}")
                print(f"   {resp.text[:200]}")
                
    except Exception as e:
        print(f"❌ ERROR: {e}")
    
    return None

def print_result(result, tipo):
    """Print creation result details."""
    status = result.get('status', 'unknown')
    print(f"\n📊 Result:")
    print(f"  Status: {status}")
    
    if "criterios" in result:
        c = result["criterios"]
        arquivos = c.get('arquivos_gerados', False)
        container = c.get('container_up', False)
        health = c.get('health_ok', False)
        
        print(f"\n  ✅ Arquivos: {arquivos}" if arquivos else f"  ❌ Arquivos: {arquivos}")
        print(f"  ✅ Container: {container}" if container else f"  ❌ Container: {container}")
        print(f"  ✅ Health: {health}" if health else f"  ❌ Health: {health}")
    
    if "agente_nome" in result:
        print(f"\n  🎯 Agent: {result['agente_nome']}")
        print(f"     Port: {result.get('porta')}")

async def main():
    """Run full test suite."""
    print(f"\n🚀 AUTONOMOUS AGENT CREATION TEST SUITE")
    print(f"{'='*60}")
    print(f"Started at: {datetime.now().strftime('%H:%M:%S')}")
    
    # Test 1: Pessoa
    pessoa_result = await test_creation(
        "pessoa",
        "Criar uma nova pessoa agente chamada TestadorAutonomo01, especializado em validação de pipelines. Comportamento vibrante, criatividade 0.7.",
        wait_secs=0
    )
    
    # Test 2: Programa (with long delay to ensure Flynn is ready)
    programa_result = await test_creation(
        "programa",
        "Criar um novo programa de sistema chamado ValidadorPipeline01 para validar pipelines de criação.",
        wait_secs=30
    )
    
    # Summary
    print(f"\n{'='*60}")
    print(f"📊 FINAL SUMMARY")
    print(f"{'='*60}")
    
    success_count = 0
    if pessoa_result and pessoa_result.get('status') == 'sucesso':
        print(f"✅ PESSOA: Created {pessoa_result.get('agente_nome')}")
        success_count += 1
    else:
        print(f"❌ PESSOA: Failed or incomplete")
    
    if programa_result and programa_result.get('status') == 'sucesso':
        print(f"✅ PROGRAMA: Created {programa_result.get('agente_nome')}")
        success_count += 1
    else:
        print(f"❌ PROGRAMA: Failed or incomplete")
    
    print(f"\n✅ SUCCESS: {success_count}/2 agents created")
    print(f"Finished at: {datetime.now().strftime('%H:%M:%S')}")

if __name__ == "__main__":
    asyncio.run(main())
