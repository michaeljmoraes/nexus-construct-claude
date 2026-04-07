#!/usr/bin/env python3
import httpx
import asyncio

async def check_health():
    print("🏥 HEALTH CHECK RESULTS:\n")
    
    agents = [
        ("TestadorAutonomo01", "http://localhost:5100/health"),
        ("ProgramaAuto", "http://localhost:9008/health"),
    ]
    
    async with httpx.AsyncClient(timeout=5.0) as client:
        for name, url in agents:
            try:
                resp = await client.get(url)
                if resp.status_code == 200:
                    data = resp.json()
                    status = data.get('status', 'unknown')
                    print(f"✅ {name}: {status}")
                else:
                    print(f"❌ {name}: Status {resp.status_code}")
            except Exception as e:
                print(f"❌ {name}: {e}")

asyncio.run(check_health())
