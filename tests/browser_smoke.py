"""Browser JS/DOM test using TestClient bridge; no localhost network required."""
import os,tempfile
from pathlib import Path
from playwright.sync_api import sync_playwright
from fastapi.testclient import TestClient
from civicai import main

def run():
    os.environ['CIVICAI_EXPERIMENTAL_TEXT']='1'
    with tempfile.TemporaryDirectory() as td:
        main.TOKEN='synthetic-test-only';main.DB=str(Path(td)/'test.sqlite3')
        client=TestClient(main.app)
        with sync_playwright() as p:
            b=p.chromium.launch(headless=True,executable_path=os.getenv('CHROMIUM_PATH','/usr/bin/chromium'),args=['--no-sandbox']);page=b.new_page(viewport={'width':1440,'height':1000});errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            def bridge(path,method,headers,body):
                r=client.request(method,path,headers=headers,content=body or None)
                return {'ok':r.is_success,'status':r.status_code,'data':r.json()}
            page.expose_function('bridgeApi',bridge)
            html=client.get('/').text.replace('<script>',"<script>window.fetch=async(path,opts={})=>{const r=await window.bridgeApi(path,opts.method||'GET',opts.headers||{},opts.body||null);return {ok:r.ok,status:r.status,json:async()=>r.data}};</script><script>",1)
            page.set_content(html);page.get_by_role('button',name='How do I apply for SNAP?',exact=True).click();page.get_by_role('button',name='Find guidance').click();page.locator('.decision').wait_for();assert page.locator('.decision').inner_text()=='ANSWER';assert page.locator('.source').count()==1;page.screenshot(path='docs/desktop-preview.png',full_page=True)
            page.get_by_role('button',name='Do I qualify for Medicaid?').click();page.get_by_role('button',name='Find guidance').click();page.get_by_text('HUMAN REVIEW',exact=True).wait_for();page.locator('#token').fill('synthetic-test-only');page.locator('#load').click();page.locator('.reviewrow').first.wait_for();page.get_by_role('button',name='acknowledged').first.click();page.get_by_text('individual_or_time_sensitive · en · acknowledged',exact=True).wait_for();page.locator('#language').select_option('ar');page.get_by_role('button',name='كيف أقدم طلب SNAP؟').click();page.get_by_role('button',name='اعرض الإرشادات').click();page.get_by_text('ANSWER',exact=True).wait_for();assert page.locator('.answer').get_attribute('dir')=='rtl';assert not errors,errors
            page.set_viewport_size({'width':390,'height':844});page.screenshot(path='docs/mobile-preview.png',full_page=True);assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');b.close()
    print('PASS: browser UI, cited answer, review queue, status transition, Arabic RTL and mobile overflow check (TestClient bridge)')
if __name__=='__main__':run()
