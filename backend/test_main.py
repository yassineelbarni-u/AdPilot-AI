import json
import os
import tempfile
import unittest
import httpx
from unittest.mock import AsyncMock, patch
from pathlib import Path
from fastapi.testclient import TestClient
import main

BRIEF={"product":"Atlas Sneakers","description":"Chaussures urbaines pour usage quotidien.","objective":"trafic","audience":"Adultes intéressés par les chaussures","location":"Casablanca","budget_mad":100,"days":7,"landing_url":None}

class AdPilotTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.old_db=main.DB
        main.DB=Path(self.tmp.name)/"test.sqlite3"
        self.env=patch.dict(os.environ, {"AI_PROVIDER":"demo","META_ENABLE":"false"})
        self.env.start()
        self.client=TestClient(main.app)
    def tearDown(self):
        self.env.stop()
        main.DB=self.old_db
        self.tmp.cleanup()
    def generation(self):
        res=self.client.post("/api/generate",json=BRIEF)
        self.assertEqual(res.status_code,200)
        return res.json()
    def test_generation(self):
        g=self.generation()
        self.assertEqual(g["total_budget_mad"],700)
        self.assertEqual(g["provider"],"demo")
        self.assertEqual(g["objective_meta"],"OUTCOME_TRAFFIC")
        self.assertEqual(len(g["plan"]["creatives"]),2)
    def test_invalid_budget(self):
        self.assertEqual(self.client.post("/api/generate",json={**BRIEF,"budget_mad":-1}).status_code,422)
    def test_validation_required(self):
        self.assertEqual(self.client.post("/api/campaigns",json={"generation":self.generation(),"confirmed":False}).status_code,400)
    def test_tampered_budget_or_objective_is_refused(self):
        generation=self.generation()
        generation["total_budget_mad"]=1
        self.assertEqual(self.client.post("/api/campaigns",json={"generation":generation,"confirmed":True}).status_code,400)
        generation=self.generation()
        generation["objective_meta"]="OUTCOME_SALES"
        self.assertEqual(self.client.post("/api/campaigns",json={"generation":generation,"confirmed":True}).status_code,400)
    def test_simulation_and_history(self):
        result=self.client.post("/api/campaigns",json={"generation":self.generation(),"mode":"simulation","confirmed":True})
        self.assertEqual(result.status_code,201)
        r=result.json()
        self.assertEqual(r["status"],"SIMULATED")
        self.assertIsNone(r["meta_campaign_id"])
        self.assertFalse(r["actual_meta_creation"])
        self.assertEqual(r["spend_mad"],0)
        self.assertEqual(self.client.get("/api/campaigns").json()[0]["id"],r["id"])
        with TestClient(main.app) as restarted_client:
            self.assertEqual(restarted_client.get("/api/campaigns").json()[0]["id"],r["id"])
    def test_simulation_package_links_and_no_external_calls(self):
        record=self.client.post('/api/campaigns',json={'generation':self.generation(),'confirmed':True}).json()
        with patch('main.httpx.AsyncClient') as network:
            response=self.client.get('/api/campaigns/'+record['id']+'/simulation')
            network.assert_not_called()
        self.assertEqual(response.status_code,200)
        package=response.json()
        self.assertTrue(package['simulation_only'])
        objects=package['objects']
        self.assertEqual(objects['adset']['campaign_id'],objects['campaign']['id'])
        for ad,creative in zip(objects['ads'],objects['creatives']):
            self.assertEqual(ad['creative_id'],creative['id'])
            self.assertEqual(ad['adset_id'],objects['adset']['id'])
            self.assertEqual(ad['status'],'PAUSED')
        self.assertEqual(package['actual_spend_mad'],0)
        self.assertIsNone(package['measured_ad_results'])
        self.assertEqual(self.client.get('/api/campaigns/unknown/simulation').status_code,404)

    def test_meta_disabled(self):
        self.assertEqual(self.client.post("/api/campaigns",json={"generation":self.generation(),"mode":"meta","confirmed":True}).status_code,403)
    def test_simulation_never_calls_meta_even_when_configured(self):
        generation=self.generation()
        with patch.dict(os.environ,{"META_ENABLE":"true","META_AD_ACCOUNT_ID":"1234","META_ACCESS_TOKEN":"TEST_ONLY"}),patch("main.httpx.AsyncClient") as mock:
            result=self.client.post("/api/campaigns",json={"generation":generation,"mode":"simulation","confirmed":True})
            self.assertEqual(result.status_code,201)
            self.assertEqual(result.json()["status"],"SIMULATED")
            mock.assert_not_called()
    def test_duplicate_simulation_returns_same_record(self):
        generation=self.generation()
        request={"generation":generation,"mode":"simulation","confirmed":True}
        first=self.client.post("/api/campaigns",json=request)
        second=self.client.post("/api/campaigns",json=request)
        self.assertEqual(first.status_code,201)
        self.assertEqual(second.status_code,201)
        self.assertEqual(first.json()["id"],second.json()["id"])
        self.assertEqual(len(self.client.get("/api/campaigns").json()),1)
    def test_meta_draft_has_no_external_call(self):
        generation=self.generation()
        with patch("main.httpx.AsyncClient") as mock:
            response=self.client.post("/api/meta/draft",json={"generation":generation})
            mock.assert_not_called()
        self.assertEqual(response.status_code,200)
        draft=response.json()
        self.assertFalse(draft["ready_for_manual_review"])
        self.assertEqual(draft["campaign"]["status"],"PAUSED")
        self.assertEqual(draft["adset"]["status"],"PAUSED")
        self.assertIn("image_hash",draft["adcreative"]["object_story_spec"]["link_data"])
    def test_ollama_readiness(self):
        response=AsyncMock()
        response.json=lambda:{"models":[{"name":"qwen2.5:3b"}]}
        response.raise_for_status=lambda:None
        with patch.dict(os.environ,{"AI_PROVIDER":"ollama","OLLAMA_MODEL":"qwen2.5:3b"}),patch("main.httpx.AsyncClient") as mock:
            mock.return_value.__aenter__.return_value.get=AsyncMock(return_value=response)
            self.assertTrue(self.client.get("/api/config").json()["ai_ready"])
            response.json=lambda:{"models":[]}
            self.assertFalse(self.client.get("/api/config").json()["ai_ready"])
    def test_openrouter_free_uses_fixed_endpoint_and_model(self):
        g=self.generation()
        response=AsyncMock()
        response.json=lambda:{"choices":[{"message":{"content":json.dumps(g["plan"])}}]}
        response.raise_for_status=lambda:None
        with patch.dict(os.environ,{"AI_PROVIDER":"openrouter_free","LLM_API_KEY":"TEST_ONLY","LLM_BASE_URL":"https://other.example","LLM_MODEL":"paid-model"}),patch("main.httpx.AsyncClient") as mock:
            post=mock.return_value.__aenter__.return_value.post=AsyncMock(return_value=response)
            self.assertTrue(self.client.get("/api/config").json()["ai_ready"])
            result=self.client.post("/api/generate",json=BRIEF)
            self.assertEqual(result.status_code,200)
            self.assertEqual(result.json()["provider"],"openrouter_free")
            self.assertEqual(post.call_args.args[0],"https://openrouter.ai/api/v1/chat/completions")
            self.assertEqual(post.call_args.kwargs["json"]["model"],"openrouter/free")
            self.assertEqual(post.call_args.kwargs["json"]["response_format"]["type"],"json_schema")
    def test_openrouter_free_requires_key(self):
        with patch.dict(os.environ,{"AI_PROVIDER":"openrouter_free","LLM_API_KEY":""}):
            self.assertFalse(self.client.get("/api/config").json()["ai_ready"])
            self.assertEqual(self.client.post("/api/generate",json=BRIEF).status_code,503)
            response=self.client.post("/api/generate?demo=true",json=BRIEF)
            self.assertEqual(response.status_code,200)
            self.assertEqual(response.json()["provider"],"demo")
            self.assertEqual(self.client.post("/api/campaigns",json={"generation":response.json(),"confirmed":True,"mode":"simulation"}).status_code,201)
    def test_real_ai_adapter_mock(self):
        g=self.generation()
        mock_response=AsyncMock()
        mock_response.json=lambda:{"message":{"content":json.dumps(g["plan"])}}
        mock_response.raise_for_status=lambda:None
        with patch.dict(os.environ,{"AI_PROVIDER":"ollama"}),patch("main.httpx.AsyncClient") as mock:
            mock.return_value.__aenter__.return_value.post=AsyncMock(return_value=mock_response)
            result=self.client.post("/api/generate",json=BRIEF)
            self.assertEqual(result.status_code,200)
            self.assertEqual(result.json()["provider"],"ollama")
            args=mock.return_value.__aenter__.return_value.post.call_args
            self.assertTrue(args.args[0].endswith("/api/chat"))
    def meta_response(self,status,data):
        return httpx.Response(status,json=data,request=httpx.Request('GET','https://graph.facebook.com/test'))
    def meta_env(self):
        return patch.dict(os.environ,{'META_ENABLE':'true','META_AD_ACCOUNT_ID':'1234','META_ACCESS_TOKEN':'TEST_ONLY'})
    def test_meta_adapter_mock_only_paused(self):
        g=self.generation()
        with self.meta_env(),patch('main.httpx.AsyncClient') as mock:
            request=mock.return_value.__aenter__.return_value.request=AsyncMock(side_effect=[self.meta_response(200,{'data':[]}),self.meta_response(200,{'id':'123456789'}),self.meta_response(200,{'id':'123456789','status':'PAUSED','objective':'OUTCOME_TRAFFIC'})])
            r=self.client.post('/api/campaigns',json={'generation':g,'confirmed':True,'mode':'meta'})
            self.assertEqual(r.status_code,201)
            self.assertEqual(r.json()['meta_verification']['status'],'PAUSED')
            payload=request.call_args_list[1].kwargs['data']
            self.assertEqual(payload['status'],'PAUSED')
            self.assertEqual(payload['is_adset_budget_sharing_enabled'],'false')
            self.assertNotIn('daily_budget',payload)
            second=self.client.post('/api/campaigns',json={'generation':g,'confirmed':True,'mode':'meta'})
            self.assertEqual(second.json()['id'],r.json()['id'])
            self.assertEqual(request.call_count,3)
    def test_meta_uncertain_result_blocks_duplicate(self):
        body={'generation':self.generation(),'confirmed':True,'mode':'meta'}
        with self.meta_env(),patch('main.httpx.AsyncClient') as mock:
            request=mock.return_value.__aenter__.return_value.request=AsyncMock(side_effect=[self.meta_response(200,{'data':[]}),self.meta_response(200,{})])
            self.assertEqual(self.client.post('/api/campaigns',json=body).status_code,502)
            self.assertEqual(self.client.post('/api/campaigns',json=body).status_code,409)
            self.assertEqual(request.call_count,2)
    def test_meta_rejection_preserves_error_and_can_retry(self):
        body={'generation':self.generation(),'confirmed':True,'mode':'meta'}
        with self.meta_env(),patch('main.httpx.AsyncClient') as mock:
            request=mock.return_value.__aenter__.return_value.request=AsyncMock(side_effect=[self.meta_response(200,{'data':[]}),self.meta_response(400,{'error':{'code':100,'error_subcode':4834011,'message':'TEST_ONLY invalid parameter'}})]*2)
            for _ in range(2):
                r=self.client.post('/api/campaigns',json=body)
                self.assertEqual(r.status_code,502)
                self.assertIn('4834011',r.json()['detail'])
                self.assertNotIn('TEST_ONLY',r.text)
            with main.database() as db:
                rows=db.execute('SELECT record FROM meta_diagnostics').fetchall()
            self.assertNotIn('TEST_ONLY',str(rows))
            self.assertEqual(request.call_count,4)
    def test_meta_existing_campaign_reused_without_post(self):
        g=self.generation()
        existing={'id':'987','name':g['plan']['name'],'status':'PAUSED','objective':'OUTCOME_TRAFFIC'}
        with self.meta_env(),patch('main.httpx.AsyncClient') as mock:
            request=mock.return_value.__aenter__.return_value.request=AsyncMock(side_effect=[self.meta_response(200,{'data':[], 'paging':{'next':'not-followed','cursors':{'after':'page2'}}}),self.meta_response(200,{'data':[existing]}),self.meta_response(200,existing)])
            r=self.client.post('/api/campaigns',json={'generation':g,'confirmed':True,'mode':'meta'})
            self.assertEqual(r.status_code,201)
            self.assertEqual(r.json()['meta_campaign_id'],'987')
            self.assertTrue(all(call.args[0]=='GET' for call in request.call_args_list))
    def test_meta_transport_failure_never_retries_post(self):
        body={'generation':self.generation(),'confirmed':True,'mode':'meta'}
        with self.meta_env(),patch('main.httpx.AsyncClient') as mock:
            request=mock.return_value.__aenter__.return_value.request=AsyncMock(side_effect=[self.meta_response(200,{'data':[]}),httpx.ReadTimeout('TEST_ONLY')])
            self.assertEqual(self.client.post('/api/campaigns',json=body).status_code,502)
            self.assertEqual(self.client.post('/api/campaigns',json=body).status_code,409)
            self.assertEqual(request.call_count,2)
    def test_meta_active_readback_not_reported_as_paused(self):
        body={'generation':self.generation(),'confirmed':True,'mode':'meta'}
        with self.meta_env(),patch('main.httpx.AsyncClient') as mock:
            mock.return_value.__aenter__.return_value.request=AsyncMock(side_effect=[self.meta_response(200,{'data':[]}),self.meta_response(200,{'id':'987'}),self.meta_response(200,{'id':'987','status':'ACTIVE','objective':'OUTCOME_TRAFFIC'})])
            self.assertEqual(self.client.post('/api/campaigns',json=body).status_code,502)
            self.assertEqual(self.client.get('/api/campaigns').json(),[])
if __name__=='__main__':
    unittest.main()
