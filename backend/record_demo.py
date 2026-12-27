import os
import time
from pathlib import Path
from playwright.sync_api import sync_playwright

output = Path(__file__).resolve().parent.parent / 'demo'
output.mkdir(exist_ok=True)
with sync_playwright() as p:
    browser = p.chromium.launch(headless=True, executable_path='/usr/bin/google-chrome', args=['--no-sandbox'])
    context = browser.new_context(viewport={'width': 1440, 'height': 900}, device_scale_factor=1, record_video_dir=str(output), record_video_size={'width': 1440, 'height': 900})
    page = context.new_page()
    page.goto('http://127.0.0.1:5173/', wait_until='networkidle')
    time.sleep(2)
    page.get_by_role('button', name='Générer un exemple de plan').click()
    page.get_by_label('Nom de campagne').wait_for()
    time.sleep(3)
    page.get_by_label('Titre').first.fill('Atlas Sneakers — variante personnalisée')
    page.locator('.adpreview').get_by_text('Atlas Sneakers — variante personnalisée', exact=True).wait_for()
    time.sleep(2)
    page.get_by_role('button', name='Préparer les brouillons Meta').click()
    page.get_by_text('Paramètres manquants pour un envoi Meta').wait_for()
    page.get_by_text('Paramètres manquants pour un envoi Meta').scroll_into_view_if_needed()
    time.sleep(3)
    page.get_by_label('Je valide les données', exact=False).check()
    page.get_by_role('button', name='Enregistrer la simulation').click()
    page.get_by_text('Simulation enregistrée', exact=False).wait_for()
    page.get_by_text('Simulation enregistrée', exact=False).scroll_into_view_if_needed()
    time.sleep(3)
    with page.expect_download() as download:
        page.get_by_role('button', name='Construire et exporter le dossier de simulation').click()
    download.value.save_as(str(output/'AdPilot-simulation.json'))
    page.get_by_text('Simulation complète · objets locaux').scroll_into_view_if_needed()
    time.sleep(4)
    page.get_by_text('Inspecter les objets et leurs identifiants').click()
    time.sleep(4)
    page.locator('#historique').scroll_into_view_if_needed()
    time.sleep(3)
    page.screenshot(path=str(output/'capture.png'), full_page=True)
    video = page.video
    context.close()
    browser.close()
    print(video.path())
