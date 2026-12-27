"""Record the full UI workflow with real Meta parent creation and honest provenance captions."""
import json,time,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parent.parent
ARCHIVE=ROOT/'demo-archives'
ARCHIVE.mkdir(exist_ok=True)
NAME='AdPilot | Démonstration FGMED | Sandbox PAUSED'
with sync_playwright() as p:
    browser=p.chromium.launch(headless=True,executable_path='/usr/bin/google-chrome',args=['--no-sandbox'])
    context=browser.new_context(viewport={'width':1440,'height':1000},record_video_dir=tempfile.mkdtemp(prefix='adpilot-recruiter-'),record_video_size={'width':1440,'height':1000})
    page=context.new_page()
    page.goto('http://127.0.0.1:5173/',wait_until='networkidle')
    page.evaluate('''() => {const n=document.createElement('div');n.id='demo-caption';n.style.cssText='position:fixed;bottom:16px;left:250px;right:20px;z-index:99999;padding:16px 22px;border:1px solid #6ae3bb;border-radius:12px;background:#081222f5;color:#f2f5ff;font:600 18px system-ui;line-height:1.5;box-shadow:0 4px 30px #0008;pointer-events:none';document.body.appendChild(n);document.documentElement.style.scrollPaddingBottom='120px';}''')
    def caption(text,seconds=4):
        page.locator('#demo-caption').evaluate('(el,text)=>el.textContent=text',text)
        time.sleep(seconds)
    caption('AdPilot AI · Yassine El Barni · FST Mohammedia\nPrototype personnel : préparation de campagnes et intégration Meta Sandbox.',5)
    page.get_by_label('Produit ou service').fill('Atlas Sneakers — démonstration')
    page.locator('form textarea').fill('Chaussures urbaines légères pour un usage quotidien. Produit fictif utilisé pour cette démonstration.')
    page.get_by_label('Page de destination (facultatif)').fill('https://example.com/chaussures')
    page.get_by_label('Budget / jour (DH)').scroll_into_view_if_needed()
    caption('01 · Brief : produit, audience, Casablanca, objectif trafic.\nBudget indicatif : 100 DH/jour × 7 jours = 700 DH. Aucun budget réel transmis à Meta.',5)
    caption('02 · Génération du plan en mode démonstration.\nLes textes utilisent des règles : aucune génération par modèle IA dans cette vidéo.',4)
    with page.expect_response(lambda r:'/api/generate' in r.url and r.request.method=='POST') as generated:
        page.get_by_role('button',name='Générer un exemple de plan').click()
    assert generated.value.ok
    g=generated.value.json();assert g['provider']=='demo';assert g['total_budget_mad']==700
    page.get_by_label('Nom de campagne').fill(NAME)
    page.get_by_label('Nom de campagne').scroll_into_view_if_needed()
    caption('Plan structuré : stratégie, audience proposée, placements et budget prévisionnel.\nLes champs sont modifiables avant validation.',5)
    page.get_by_label('Titre',exact=True).first.fill('Atlas Sneakers — découvrez la collection')
    page.locator('.adpreview').first.scroll_into_view_if_needed()
    caption('03 · Édition humaine et aperçu du texte publicitaire.\nDeux variantes sont proposées pour préparer un futur test comparatif.',5)
    page.get_by_role('heading',name='Indicateurs à suivre').scroll_into_view_if_needed()
    caption('Indicateurs proposés : CTR, CPC et visites.\nCe sont des indicateurs à suivre ; aucun résultat publicitaire mesuré.',4)
    page.get_by_role('button',name='Préparer les brouillons Meta').click()
    page.get_by_text('Paramètres manquants pour un envoi Meta',exact=False).scroll_into_view_if_needed()
    caption('04 · Brouillons locaux : campagne, Ad Set et création.\nLa Page et l’image restent à configurer pour une annonce complète.',5)
    page.get_by_text('Voir les objets préparés',exact=True).click()
    time.sleep(3)
    page.locator('.validation select').select_option('meta')
    page.get_by_label('Je valide les données',exact=False).check()
    page.get_by_role('button',name='Créer la campagne PAUSED',exact=True).scroll_into_view_if_needed()
    caption('05 · Validation humaine et choix de la vraie API Meta.\nSeule la campagne parente sera créée en pause, sans Ad Set, annonce ni budget réel.',5)
    with page.expect_response(lambda r:r.url.endswith('/api/campaigns') and r.request.method=='POST',timeout=180000) as created:
        page.get_by_role('button',name='Créer la campagne PAUSED',exact=True).click()
    response=created.value
    if not response.ok:
        raise RuntimeError('Création non confirmée : HTTP '+str(response.status))
    record=response.json()
    assert record['actual_meta_creation'] is True
    assert record['meta_verification']['status']=='PAUSED'
    page.locator('.success').scroll_into_view_if_needed()
    caption('06 · Succès confirmé par la vraie API Meta Sandbox.\nIdentifiant de campagne : '+record['meta_campaign_id']+' · Statut : PAUSED.',6)
    row=page.locator('.historyrow').filter(has_text=record['meta_campaign_id'])
    row.locator('summary').click()
    row.scroll_into_view_if_needed()
    caption('07 · Historique persistant : identifiant Meta, provenance des textes et statut.\nUne nouvelle lecture de Meta va vérifier que la campagne reste en pause.',4)
    with page.expect_response(lambda r:r.url.endswith('/verify') and r.request.method=='POST',timeout=120000) as verified:
        row.get_by_role('button',name='Vérifier le statut auprès de Meta').click()
    assert verified.value.ok
    result=verified.value.json()
    assert result['meta_verification']['status']=='PAUSED'
    assert result['meta_verification']['effective_status']=='PAUSED'
    caption('Vérification réussie : status=PAUSED et effective_status=PAUSED.\nAucune activation, aucune diffusion demandée et aucun budget réel créé.',6)
    page.screenshot(path=str(ARCHIVE/'recruiter-demo-confirmed.png'))
    caption('React · FastAPI · Pydantic · SQLite · Meta Marketing API\nRéalisé : préparation, édition, validation, campagne parente en pause et vérification API.\nÀ finaliser : génération par IA et publication complète des annonces.',7)
    video=page.video
    context.close();browser.close()
    proof={'local_record_id':record['id'],'meta_campaign_id':record['meta_campaign_id'],'generation_provider':'demo','actual_meta_creation':True,'meta_readback':result['meta_verification'],'frontend_verified':True,'video_scope':'Parcours UI complet, création campagne parente en pause, aucun Ad Set ni annonce créé.'}
    (ARCHIVE/'recruiter-demo-proof.json').write_text(json.dumps(proof,ensure_ascii=False,indent=2))
    (ARCHIVE/'recruiter-video-source.txt').write_text(str(video.path()))
    print(json.dumps(proof,ensure_ascii=False))
    print('VIDEO_SOURCE',video.path())
