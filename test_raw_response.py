#!/usr/bin/env python3
"""Simple test to see raw response."""

import asyncio
import httpx
import json

async def test():
    missao = {
        "descricao": "Criar um novo programa de sistema chamado ValidadorPipeline01 para validar pipelines.",
        "executar_async": False,
        "modo_operacional": "autonomo_full",
        "requested_by": "delphus",
        "owned_by": "flynn"
    }
    
    print("📤 Sending PROGRAMA creation mission...")
    async with httpx.AsyncClient(timeout=300.0) as client:
        resp = await client.post(
            "http://localhost:8090/missao",
            json=missao,
            headers={"Content-Type": "application/json"}
        )
        
        print(f"Status: {resp.status_code}")
        print(f"Content-Type: {resp.headers.get('content-type')}")
        print(f"\nResponse text:\n{resp.text[:2000]}")
        
        if resp.status_code == 200:
            try:
                data = resp.json()
                print(f"\n\nJSON parsed successfully. Keys: {data.keys()}")
                if "resultado" in data:
                    print(f"Resultado keys: {data['resultado'].keys()}")
                    print(f"Resultado status: {data['resultado'].get('status')}")
            except Exception as e:
                print(f"Failed to parse JSON: {e}")

asyncio.run(test())
