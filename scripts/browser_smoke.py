"""Development-only Chromium test. Set CHROMIUM_EXECUTABLE for a system browser."""
import csv
import os
import subprocess
import sys
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

URL='http://127.0.0.1:8766'
def main():
    server=subprocess.Popen([sys.executable,'-m','beamlab.server','--port','8766'])
    try:
        for _ in range(60):
            try:
                with urllib.request.urlopen(URL,timeout=1): break
            except OSError: time.sleep(.1)
        else: raise RuntimeError('Server failed to start')
        with sync_playwright() as p:
            options={}
            if os.getenv('CHROMIUM_EXECUTABLE'):options['executable_path']=os.environ['CHROMIUM_EXECUTABLE']
            browser=p.chromium.launch(**options)
            page=browser.new_page(viewport={'width':1440,'height':1100},accept_downloads=True)
            errors=[];page.on('pageerror',lambda e:errors.append(str(e)))
            page.goto(URL);expect(page.locator('#status')).to_have_text('Solved 16 elements.')
            expect(page.locator('#deflection')).to_have_text('5.208 mm')
            page.locator('#preset').click();expect(page.locator('#status')).to_have_text('Solved 16 elements.')
            expect(page.locator('#deflection')).to_have_text('0.610 mm')
            page.locator('#converge').click();expect(page.locator('#status')).to_have_text('Convergence study complete.')
            expect(page.locator('#convergence tr')).to_have_count(7)
            with page.expect_download() as e:page.locator('#export').click()
            with open(e.value.path(),encoding='utf-8') as f:assert len(list(csv.DictReader(f)))>100
            expect(page.locator('#moment polyline')).to_have_count(1)
            Path('artifacts').mkdir(exist_ok=True);page.screenshot(path='artifacts/beamlab.png',full_page=True)
            page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
            assert not errors,errors
            browser.close()
        print('Browser smoke test passed.')
    finally:
        server.terminate();server.wait(timeout=10)
if __name__=='__main__':main()
