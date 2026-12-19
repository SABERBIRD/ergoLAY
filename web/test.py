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
        return [name,[x.n,x.previous,100*x.home/x.n,100*x.left/x.n,100*x.same/x.trans,100*x.jump/x.trans,100*x.altLetters/x.n,x.alt,x.used,x.multiple,x.full,x.broken,x.middle,...x.directions.flat(),x.effort,...Object.values(x.paths).flatMap(r=>[r.all,r.flat]),x.physical]]
    }))]))""")
    order=['ytsuken']+[str(i) for i in range(1,9)]+['1g'+str(i) for i in range(5)]+['2a'+str(i) for i in range(19)]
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
        assert tab.evaluate("document.querySelector('#board').parentElement.scrollWidth>document.querySelector('#board').parentElement.clientWidth")
        tab.click('#zoom')
        tab.click('#swap')
        assert tab.input_value('#a')=='2a11'
        tab.select_option('#corpus','custom')
        tab.fill('#input','234')
        tab.wait_for_selector('#empty')
        tab.fill('#input','Їжак їв ґудзик')
        tab.wait_for_selector('#board')
        assert '12 літер' in tab.inner_text('#count')
    tab=browser.new_page()
    tab.on('pageerror',lambda e:errors.append(str(e)))
    tab.evaluate("location.hash='heat'")
    tab.set_content((root/'index.html').read_text())
    for width in [1280,390]:
        tab.set_viewport_size({'width':width,'height':940})
        for kind in ['ansi','split']:
            tab.click('#'+kind)
            for mode in ['heat','fingers']:
                tab.click('button[value='+mode+']')
                assert tab.is_visible('#firstBoard') and not tab.is_visible('#basis')
                assert tab.evaluate('document.body.scrollWidth<=innerWidth')
                assert tab.locator('#firstBoard [data-id="38"] text').first.text_content()=='о'
                assert tab.locator('#board [data-id="31"] text').first.text_content()=='о'
                if mode=='heat':
                    assert tab.evaluate('''()=>document.querySelector('#firstBoard [data-id="38"] rect:nth-child(2)').getAttribute('fill')===document.querySelector('#board [data-id="31"] rect:nth-child(2)').getAttribute('fill')''')
                    tab.locator('section').screenshot(path=f'/tmp/heat{width}{kind}.png')
                tab.locator('#firstBoard .key').first.click()
                assert 'натискань' in tab.inner_text('#firstInfo')
                tab.locator('#board .key').first.click()
                assert 'натискань' in tab.inner_text('#info')
    tab.select_option('#corpus','custom')
    tab.fill('#input','ООа')
    tab.locator('#count').filter(has_text='3 літер').wait_for()
    assert tab.evaluate('[first.shift[1],last.shift[10]]')==[2,2]
    assert tab.evaluate('Math.abs(sum(Object.values(last.work))-1)<1e-9')
    tab.click('button[value=heat]')
    tab.click('#solo')
    assert not tab.is_visible('#firstBoard') and tab.is_visible('button[value=heat][aria-pressed=true]')
    tab=browser.new_page(viewport={'width':390,'height':940})
    tab.on('pageerror',lambda e:errors.append(str(e)))
    tab.evaluate("location.hash='rolls'")
    tab.set_content((root/'index.html').read_text())
    assert tab.input_value('#a')=='2a12' and tab.input_value('#b')=='2a13'
    assert tab.is_visible('#table') and tab.evaluate('document.body.scrollWidth<=innerWidth')
    for ids in [[29,30,31,32],[38,37,36,35]]:
        def movement(pattern):
            text=''.join(tab.evaluate('id=>layouts["2a13"][id][0]',ids[i]) for i in pattern)
            return tab.evaluate('t=>analyze(layouts["2a13"],count(t))',text)
        assert movement([0,1])['inward']==1 and movement([1,0])['outward']==1
        assert movement([0,1,0])['startIn']==1 and movement([1,0,1])['startOut']==1
        assert movement([0,1,0,1])['startOut']==0
        assert movement([0,1,2,3])['runs']['4']['in']==1
        assert movement([3,2,1,0])['runs']['4']['out']==1
        assert movement([0,1,2,0])['runs']['4']['in']==1
        assert movement([0,1,2,3])['effort'] < movement([3,2,1,0])['effort']
    assert tab.evaluate("count('аб вг')[5]") == {}
    tab=browser.new_page()
    tab.on('pageerror',lambda e:errors.append(str(e)))
    tab.evaluate("location.hash='2a14'")
    tab.set_content((root/'index.html').read_text())
    assert tab.input_value('#a')=='2a13' and tab.input_value('#b')=='2a14'
    assert tab.is_visible('#firstBoard') and tab.is_visible('#board')
    assert tab.evaluate("layouts['2a14'][31].slice(0,2)")==['о','ф']
    tab=browser.new_page()
    tab.on('pageerror',lambda e:errors.append(str(e)))
    tab.evaluate("location.hash='2a15'")
    tab.set_content((root/'index.html').read_text())
    assert tab.input_value('#a')=='2a14' and tab.input_value('#b')=='2a15'
    assert tab.evaluate("layouts['2a15'][43].slice(0,2)")==['я','ё']
    assert tab.evaluate("layouts['2a15'][44].slice(0,2)")==['ю','ы']
    assert tab.is_visible('#layers') and tab.is_visible('#table')
    tab.select_option('#corpus','custom')
    tab.fill('#input','даф фф афі')
    tab.locator("#count").filter(has_text="8 літер").wait_for()
    assert tab.evaluate('[last.altLetters,last.alt,last.used,last.multiple,last.middle]')==[4,3,3,0,1]
    assert tab.locator('#layers .interrupted').count()==2
    tab.fill('#input','щфщ шфш шоф фоф')
    tab.locator("#count").filter(has_text="12 літер").wait_for()
    assert tab.evaluate('[last.altLetters,last.alt,last.multiple,last.repeats]')==[7,5,1,3]
    assert tab.evaluate("last.alt===sum(Object.values(last.chars).map(c=>c.alt))")
    tab.fill('#input','бао баф бфо ьфо')
    tab.evaluate("compute()")
    assert tab.evaluate("last.full===1 && last.broken===1")
    assert tab.evaluate('last.runs[3].in===1')
    for width in [390,1280]:
        tab.set_viewport_size({'width':width,'height':940})
        assert tab.evaluate('document.body.scrollWidth<=innerWidth')
    for down,up in [([15,30,44],[42,30,17]),([24,37,49],[51,37,22])]:
        def steps(ids):
            return tab.evaluate("""ids=>{
                const l=layouts['2a15']
                return analyze(l,count(ids.map(i=>l[i][0]).join(''))).directions
            }""", ids)
        assert steps(down)==[[0,0,2],[0,0,0]]
        assert steps(up)==[[2,0,0],[0,0,0]]
        assert steps(up[::-1])==[[0,0,0],[0,0,2]]
    tab.select_option('#corpus','ud')
    old=tab.evaluate('last.effort')
    assert tab.input_value('#uphill')=='0'
    tab.select_option('#uphill','0.6')
    assert tab.evaluate('last.effort') > old
    for route,base in [('1g4-2a15','1g4'),('ua-2a15','ytsuken')]:
        tab=browser.new_page(viewport={'width':390,'height':940})
        tab.on('pageerror',lambda e:errors.append(str(e)))
        tab.evaluate('hash=>location.hash=hash',route)
        tab.set_content((root/'index.html').read_text())
        assert tab.input_value('#a')==base and tab.input_value('#b')=='2a15'
        assert tab.is_visible('#directionsData') and tab.is_visible('#layers')
        assert tab.evaluate('document.body.scrollWidth<=innerWidth')
        tab.locator('#directions').screenshot(path='/tmp/'+route+'.png')
    tab=browser.new_page(viewport={'width':390,'height':940})
    tab.on('pageerror',lambda e:errors.append(str(e)))
    tab.evaluate("location.hash='1g4-2a16'")
    tab.set_content((root/'index.html').read_text())
    assert tab.input_value('#a')=='1g4' and tab.input_value('#b')=='2a16'
    assert tab.is_visible('#rollTable') and tab.evaluate('document.body.scrollWidth<=innerWidth')
    assert tab.evaluate('[last.alt,last.full,last.paths[3].flat,last.paths[4].all]')==[26999,8584,2377,333]
    tab.select_option('#corpus','custom')
    tab.fill('#input','Хай сто кар фаф')
    tab.evaluate("compute()")
    assert tab.evaluate('[last.n,last.alt,last.altLetters,last.paths[3].flat,last.full]')==[12,2,3,2,3]
    assert '↓Хай↑' in tab.inner_text('#layers')
    assert tab.evaluate('sum(Object.values(last.chars).map(c=>c.heat))===12')
    tab=browser.new_page()
    tab.on('pageerror',lambda e:errors.append(str(e)))
    tab.evaluate("location.hash='ua-2a17'")
    tab.set_content((root/'index.html').read_text())
    assert tab.input_value('#a')=='ytsuken' and tab.input_value('#b')=='2a17'
    assert tab.evaluate('last.effort') == scores['ud']['2a17'][19]
    sample = """Ній Яф, п’ять! "Тут?" п'ять. «Це»"""
    result=tab.evaluate("t=>analyze(layouts['2a17'],count(t))",sample)
    assert result['spaces']==5 and result['punctuation']==10 and result['symbolShift']==7
    custom=result['effort']
    from punctuation import Sample
    from model17 import evaluate
    expected=evaluate('2a17',o.read(root/'layouts/2a17/ergoLAY2a17.uk.ansi.txt'),Sample(sample,o.UA))['score']
    assert abs(custom-expected)<1e-8
    tab=browser.new_page()
    tab.on('pageerror',lambda e:errors.append(str(e)))
    tab.evaluate("location.hash='2a18'")
    tab.set_content((root/'index.html').read_text())
    assert tab.input_value('#a')=='2a17' and tab.input_value('#b')=='2a18'
    assert tab.evaluate('[last.chars["б"].layer,last.chars["ь"].layer,last.full,last.alt]')==[0,0,13806,22413]
    assert abs(tab.evaluate('last.effort')-2.5793909424)<1e-8
    assert not errors,errors
    browser.close()
    print('Browser checks passed',flush=True)
    import json
    Path('/tmp/ergoscores.json').write_text(json.dumps(scores))
