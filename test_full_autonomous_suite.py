#!/usr/bin/env python3
"""Complete autonomous creation test: pessoa + programa + filesystem validation."""

import asyncio
import httpx
import json
from pathlib import Path
import subprocess

async def test_person_creation():
    """Test PESSOA agent autonomous creation."""
    print("\n" + "="*60)
    print("🧑 TESTE 1: PESSOA Agent Autonomous Creation")
    print("="*60)
    
    missao = {
        "descricao": "Criar uma nova pessoa agente chamada TestadorAutonomo01 especializado em validação de pipelines. Comportamento vibrante, criatividade 0.7.",
        "executar_async": False,
        "modo_operacional": "autonomo_full",
        "requested_by": "delphus",
        "owned_by": "flynn"
    }
    
    print("\n📤 Sending mission to Flynn...")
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
                print(f"✅ Response received in {elapsed:.1f}s ({elapsed//60:.0f}m {elapsed%60:.0f}s)")
                
                if "resultado" in data:
                    result = data["resultado"]
                    status = result.get('status', 'unknown')
                    print(f"\n✅ Status: {status}")
                    
                    if "criterios" in result:
                        c = result["criterios"]
                        print(f"\n📋 Criteria:")
                        arquivos = c.get('arquivos_gerados', False)
                        container = c.get('container_up', False)
                        health = c.get('health_ok', False)
                        print(f"  ✅ Arquivos gerados: {arquivos}" if arquivos else f"  ❌ Arquivos gerados: {arquivos}")
                        print(f"  ✅ Container up: {container}" if container else f"  ❌ Container up: {container}")
                        print(f"  ✅ Health OK: {health}" if health else f"  ❌ Health OK: {health}")
                    
                    if "agente_nome" in result:
                        agente = result['agente_nome']
                        porta = result.get('porta')
                        print(f"\n🎯 Agent Details:")
                        print(f"  Name: {agente}")
                        print(f"  Port: {porta}")
                        
                        # Verify filesystem
                        agent_dir = Path(f"agents/{agente}")
                        if agent_dir.exists():
                            print(f"\n✅ Agent directory exists: {agent_dir}")
                            files = list(agent_dir.glob("*"))
                            print(f"  Files: {len(files)} items")
                            for f in sorted(files)[:10]:
                                print(f"    - {f.name}")
                        
                        return {"name": agente, "port": porta, "status": status}
                
                return None
            else:
                print(f"❌ ERROR: Status {resp.status_code}")
                print(resp.text[:500])
                return None
                
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return False

async def test_program_creation():
    """Test PROGRAMA autonomous creation."""
    print("\n" + "="*60)
    print("⚙️  TESTE 2: PROGRAMA Autonomous Creation")
    print("="*60)
    
    print("\n⏳ Waiting 10 seconds before program creation...")
    await asyncio.sleep(10)
    
    missao = {
        "descricao": "Criar um novo programa de sistema chamado ValidadorPipeline01 para validar pipelines de criação. Executar verificações determinísticas.",
        "executar_async": False,
        "modo_operacional": "autonomo_full",
        "requested_by": "delphus",
        "owned_by": "flynn"
    }
    
    print("\n📤 Sending mission to Flynn...")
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
                print(f"✅ Response received in {elapsed:.1f}s ({elapsed//60:.0f}m {elapsed%60:.0f}s)")
                
                if "resultado" in data:
                    result = data["resultado"]
                    status = result.get('status', 'unknown')
                    print(f"\n✅ Status: {status}")
                    
                    if "criterios" in result:
                        c = result["criterios"]
                        print(f"\n📋 Criteria:")
                        arquivos = c.get('arquivos_gerados', False)
                        container = c.get('container_up', False)
                        health = c.get('health_ok', False)
                        print(f"  ✅ Arquivos gerados: {arquivos}" if arquivos else f"  ❌ Arquivos gerados: {arquivos}")
                        print(f"  ✅ Container up: {container}" if container else f"  ❌ Container up: {container}")
                        print(f"  ✅ Health OK: {health}" if health else f"  ❌ Health OK: {health}")
                    
                    if "agente_nome" in result:
                        agente = result['agente_nome']
                        porta = result.get('porta')
                        print(f"\n🎯 Program Details:")
                        print(f"  Name: {agente}")
                        print(f"  Port: {porta}")
                        
                        # Verify filesystem
                        agent_dir = Path(f"agents/{agente}")
                        if agent_dir.exists():
                            print(f"\n✅ Program directory exists: {agent_dir}")
                            files = list(agent_dir.glob("*"))
                            print(f"  Files: {len(files)} items")
                            for f in sorted(files)[:10]:
                                print(f"    - {f.name}")
                        
                        return {"name": agente, "port": porta, "status": status}
                
                return None
            else:
                print(f"❌ ERROR: Status {resp.status_code}")
                print(resp.text[:500])
                return None
                
    except Exception as e:
        print(f"❌ ERROR: {e}")
        return False

async def validate_containers():
    """Validate the containers are actually running."""
    print("\n" + "="*60)
    print("🐳 Docker Validation")
    print("="*60)
    
    try:
        result = subprocess.run(
            ["docker", "compose", "-f", "infra/docker-compose.yml", "ps"],
            capture_output=True,
            text=True,
            timeout=10
        )
        if result.returncode == 0:
            lines = result.stdout.split('\n')
            for line in lines:
                if 'testador' in line.lower() or 'validador' in line.lower():
                    print(line)
    except Exception as e:
        print(f"⚠️  Could not check containers: {e}")

async def main():
    """Run all tests."""
    print("\n🚀 AUTONOMOUS Agent CREATION TEST SUITE")
    print("="*60)
    
    # Test 1: Person
    person_result = await test_person_creation()
    
    # Test 2: Program
    program_result = await test_program_creation()
    
    # Validation
    await validate_containers()
    
    # Summary
    print("\n" + "="*60)
    print("📊 SUMMARY")
    print("="*60)
    
    if person_result:
        print(f"✅ Person agent created: {person_result.get('name')} (port {person_result.get('port')})")
    else:
        print("❌ Person agent creation FAILED")
    
    if program_result:
        print(f"✅ Program created: {program_result.get('name')} (port {program_result.get('port')})")
    else:
        print("❌ Program creation FAILED")
    
    print("\n✅ TEST SUITE COMPLETE!")

if __name__ == "__main__":
    asyncio.run(main())
