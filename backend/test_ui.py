"""Optional E2E: start the app in demo mode on an empty temporary database.
Install playwright and chromium independently, then run: python test_ui.py.
Set CHROMIUM_EXECUTABLE if using an existing compatible Chromium installation.
"""
import os
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    kwargs={"headless":True}
    if os.environ.get("CHROMIUM_EXECUTABLE"):
        kwargs.update(executable_path=os.environ["CHROMIUM_EXECUTABLE"],args=["--no-sandbox","--disable-dev-shm-usage","--disable-gpu"])
    browser=p.chromium.launch(**kwargs)
    page=browser.new_page(viewport={"width":1440,"height":1180},device_scale_factor=1)
    page.goto(os.environ.get("ADPILOT_UI_URL","http://127.0.0.1:5173"))
    page.get_by_role("button",name="Générer un exemple de plan").click()
    page.get_by_label("Nom de campagne").wait_for()
    page.get_by_label("Titre").first.fill("Atlas Sneakers — nouvelle variante")
    page.get_by_text("Atlas Sneakers — nouvelle variante",exact=True).wait_for()
    page.get_by_role("button",name="Préparer les brouillons Meta").click()
    page.get_by_text("Paramètres manquants pour un envoi Meta").wait_for()
    page.get_by_label("Je valide les données",exact=False).check()
    page.get_by_role("button",name="Enregistrer la simulation").click()
    page.get_by_text("Simulation enregistrée",exact=False).wait_for()
    assert page.get_by_text("SIMULATED",exact=True).count()>=1
    page.evaluate("window.scrollTo(0,0)")
    if os.environ.get("SCREENSHOT"):
        page.screenshot(path=os.environ["SCREENSHOT"],full_page=True)
    print("UI E2E OK: brief -> génération -> confirmation -> historique")
    browser.close()
