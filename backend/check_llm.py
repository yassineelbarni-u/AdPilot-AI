"""Vérifie deux générations IA sans enregistrer ni créer de campagne."""

import asyncio
import os
import sys
from pathlib import Path

import httpx
from dotenv import load_dotenv

from main import app


BRIEFS = [
    {
        "product": "Atlas Sneakers",
        "description": "Chaussures urbaines légères pour un usage quotidien.",
        "objective": "trafic",
        "audience": "Adultes intéressés par la mode",
        "location": "Casablanca",
        "budget_mad": 100,
        "days": 7,
    },
    {
        "product": "Carnet artisanal",
        "description": "Carnet relié à la main pour prendre des notes au quotidien.",
        "objective": "ventes",
        "audience": "Adultes intéressés par la papeterie",
        "location": "Rabat",
        "budget_mad": 60,
        "days": 5,
    },
]


async def main():
    load_dotenv(Path(__file__).resolve().parent.parent / ".env")
    if os.getenv("AI_PROVIDER") != "openrouter_free" or not os.getenv("LLM_API_KEY"):
        print("Configurez AI_PROVIDER=openrouter_free et LLM_API_KEY dans .env.", file=sys.stderr)
        return 2

    async with httpx.AsyncClient(transport=httpx.ASGITransport(app=app), base_url="http://adpilot.local", timeout=120) as client:
        for brief in BRIEFS:
            response = await client.post("/api/generate", json=brief)
            if response.status_code != 200:
                print(f"Échec pour {brief['product']} : {response.status_code} {response.json().get('detail')}", file=sys.stderr)
                return 1
            result = response.json()
            if result["provider"] != "openrouter_free" or len(result["plan"]["creatives"]) < 2:
                print(f"Plan incomplet pour {brief['product']}.", file=sys.stderr)
                return 1
            expected = brief["budget_mad"] * brief["days"]
            if result["total_budget_mad"] != expected:
                print(f"Budget incorrect pour {brief['product']}.", file=sys.stderr)
                return 1
            print(f"OK {brief['product']} : {len(result['plan']['creatives'])} variantes, budget {expected} DH")
    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
