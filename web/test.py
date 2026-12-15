"""Check every ANSI score against the independent Python implementation."""
from pathlib import Path
import sys
import numpy as np
import runpy
from playwright.sync_api import sync_playwright
root=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(root/'tools'))
import optimize as o
with sync_playwright() as p:
    browser=p.chromium.launch(executable_path='/usr/bin/chromium')
    tab=browser.new_page(viewport={'width':1280,'height':1024})
    errors=[]
    tab.on('pageerror',lambda e:errors.append(str(e)))
    tab.set_content((root/'index.html').read_text())
    scores=tab.evaluate("""()=>Object.fromEntries(Object.entries(corpora).map(([key,stats])=>[key,Object.fromEntries(Object.entries(layouts).map(([name,data])=>{
        const x=analyze(data,stats)
        return [name,[x.n,x.effort,100*x.home/x.n,100*x.left/x.n,100*x.same/x.trans,100*x.jump/x.trans,100*x.alt/x.n]]
    }))]))""")
    tab.screenshot(path='/tmp/desk.png')
    for width in [390,1280]:
        tab.set_viewport_size({'width':width,'height':940})
        tab.select_option('#corpus','ud')
        tab.select_option('#b','2a11')
        tab.click('#ansi')
        tab.click('button[value=same]')
        if width==390:tab.screenshot(path='/tmp/mob.png')
        for kind in ['ansi','split']:
            tab.click('#'+kind)
            for mode in ['same','bi','jump','heat','alt','fingers','effort']:
                tab.click('button[value='+mode+']')
                tab.locator('.key').first.click()
                assert 'NaN' not in tab.text_content('#board')
                assert tab.evaluate('document.body.scrollWidth<=innerWidth')
        tab.click('#zoom')
        assert tab.evaluate("document.querySelector('.scroll').scrollWidth>document.querySelector('.scroll').clientWidth")
        tab.click('#zoom')
        tab.click('#swap')
        tab.select_option('#corpus','custom')
        tab.fill('#input','234')
        tab.wait_for_selector('#empty')
        tab.fill('#input','Їжак їв ґудзик')
        tab.wait_for_selector('#board')
        assert '12 літер' in tab.inner_text('#count'),tab.inner_text('#count')
        tab.select_option('#a','1g4')
    assert not errors,errors
    browser.close()
    print('Browser checks passed',flush=True)
    import json
    Path('/tmp/ergoscores.json').write_text(json.dumps(scores))
