"""Run an authorized PAUSED parent-campaign test; persist redacted evidence locally."""
import asyncio
import json
from pathlib import Path
from dotenv import load_dotenv
import httpx

ROOT=Path(__file__).resolve().parent.parent
load_dotenv(ROOT/'.env',override=True)
import main

async def run():
    brief=main.Brief(product='AdPilot Sandbox',description='Produit fictif pour tester la création technique de campagne parente en pause.',objective='trafic',audience='Adultes intéressés par les produits de démonstration',location='Casablanca',budget_mad=100,days=7)
    # Explicitly labelled deterministic generation until a real model is configured.
    generation=await main.generate(brief,demo=True)
    generation.plan.name='AdPilot | Sandbox | PAUSED | validation backend v27'
    try:
        record=await main.create(main.CreateRequest(generation=generation,mode='meta',confirmed=True))
        verified=await main.verify_meta(record['id'])
    except main.HTTPException as e:
        print(json.dumps({'status':e.status_code,'detail':e.detail},ensure_ascii=False))
        return 1
    proof={'local_record_id':record['id'],'meta_campaign_id':record['meta_campaign_id'],'generation_provider':generation.provider,'actual_meta_creation':True,'paused_verified':verified['meta_verification'].get('status')=='PAUSED','meta_readback':verified['meta_verification'],'scope':'Campagne parente uniquement ; aucun Ad Set, annonce, budget ou activation envoyé. Budget MAD du brief indicatif, non transmis au compte USD.'}
    (ROOT/'demo/meta-sandbox-proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2))
    print(json.dumps(proof,ensure_ascii=False))
    return 0 if proof['paused_verified'] else 1

if __name__=='__main__':
    raise SystemExit(asyncio.run(run()))
