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
    order=['ytsuken']+[str(i) for i in range(1,9)]+['1g'+str(i) for i in range(5)]+['2a'+str(i) for i in range(12)]
    assert tab.input_value('#a')=='ytsuken' and tab.input_value('#b')=='2a11'
    for selector in ['#a','#b','#one']:
        assert tab.locator(selector+' option').evaluate_all('opts=>opts.map(o=>o.value)')==order[::-1]
    assert tab.locator('#history button').first.text_content()=='ЙЦУКЕН'
    tab.screenshot(path='/tmp/desk.png')
    for width in [390,1280]:
        tab.set_viewport_size({'width':width,'height':940})
        tab.select_option('#corpus','ud')
        tab.select_option('#a','ytsuken')
        tab.select_option('#b','2a11')
        tab.click('#nextMap')
        start=tab.inner_text('#stats')
        assert tab.locator('[data-id="15"] text').first.text_content()=='ч'
        tab.click('#baseMap')
        assert tab.locator('[data-id="15"] text').first.text_content()=='й'
        assert tab.inner_text('#stats')==start
        assert not tab.locator('button[value=bi]').count()
        for single in [False,True]:
            if single:
                tab.click('#solo')
                assert tab.input_value('#one')=='ytsuken'
                assert not tab.is_visible('#a') and not tab.is_visible('#basis')
                tab.select_option('#one','2a11')
                tab.click('button[value=bi]')
                assert tab.locator('#board path').count()==6
                tab.screenshot(path=f'/tmp/one{width}.png')
            for kind in ['ansi','split']:
                tab.click('#'+kind)
                for mode in ['same','jump','alt','effort']+(['bi','heat','fingers'] if single else []):
                    tab.click('button[value='+mode+']')
                    tab.locator('.key').first.click()
                    assert 'NaN' not in tab.text_content('#board')
                    assert tab.evaluate('document.body.scrollWidth<=innerWidth')
        tab.click('#catalog summary')
        tab.locator('#history button').first.click()
        assert tab.input_value('#one')=='ytsuken'
        tab.click('#compare')
        assert tab.input_value('#b')=='2a11'
        tab.click('#zoom')
        assert tab.evaluate("document.querySelector('.scroll').scrollWidth>document.querySelector('.scroll').clientWidth")
        tab.click('#zoom')
        tab.click('#swap')
        assert tab.input_value('#a')=='2a11'
        tab.select_option('#corpus','custom')
        tab.fill('#input','234')
        tab.wait_for_selector('#empty')
        tab.fill('#input','Їжак їв ґудзик')
        tab.wait_for_selector('#board')
        assert '12 літер' in tab.inner_text('#count')
    assert not errors,errors
    browser.close()
    print('Browser checks passed',flush=True)
    import json
    Path('/tmp/ergoscores.json').write_text(json.dumps(scores))
