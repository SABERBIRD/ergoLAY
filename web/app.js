const $=id=>document.getElementById(id)
const fmt=(x,d=0)=>x.toLocaleString('uk-UA',{minimumFractionDigits:d,maximumFractionDigits:d})
const signed=(x,d=0)=>(x>0?'+':'')+fmt(x,d)
const nameOf=id=>id==='ytsuken'?'ЙЦУКЕН':id.replace('g','ґ')
const sum=arr=>arr.reduce((a,b)=>a+b,0)
const letters=[...abc]
const add=(obj,k,n=1)=>obj[k]=(obj[k]||0)+n
const green='#6df3cf',orange='#ffba8b',blue='#8fcfff'
let split=false,mode='same',selected=null,stats,first,last
let solo=false,baseMap=false
const compareModes=['heat','fingers','same','effort','jump','alt']
const singleModes=['bi',...compareModes]
const captions={
 same:'Кількість переходів на іншу клавішу тим самим пальцем. Рахуємо за кінцевою літерою.',
 effort:'Внесок літер цієї клавіші в загальні зусилля на 1 000 літер.',
 jump:'Кількість переходів однією рукою через ряд або далі.',
 alt:'Скільки разів для літер клавіші потрібен AltGr.'
}
const activeMode={compare:'same',solo:'bi'}
const modes={
 same:['Один палець','Зміна кількості переходів одним пальцем на іншу клавішу. Рахуємо за кінцевою літерою.'],
 effort:['Зусилля','Зміна внеску літер у загальний бал на 1 000 літер тексту.'],
 jump:['Стрибки','Зміна кількості переходів однією рукою через ряд або далі.'],
 heat:['Теплова карта','Частка всіх літер на клавіші, включно з AltGr. Тепліший колір означає більше натискань.'],
 fingers:['Пальці','Частка натискань кожного пальця серед літер і Shift. Колір спільний для всіх його клавіш.'],
 alt:['AltGr','Зміна кількості літер, для яких потрібен AltGr.'],
 bi:['Біграми','Лінії показують найчастіші переходи між клавішами в обох напрямках. Вибери клавішу, щоб побачити її зв’язки.']
}
function count(text){
 const freq={},pairs={},skips={},triples={},quads={}
 for(const [word] of text.toLowerCase().matchAll(new RegExp('['+abc+']+','g'))){
  for(let j=0;j<word.length;j++){
   add(freq,word[j])
   if(j)add(pairs,word[j-1]+word[j])
   if(j>2)add(quads,word.slice(j-3,j+1))
   if(j>1)add(triples,word.slice(j-2,j+1))
   if(j>1)add(skips,word[j-2]+word[j])
  }
 }
 const upper={}
 const capitals=abc.toUpperCase()
 for(const c of text)if(capitals.includes(c))add(upper,c.toLowerCase())
 return [freq,pairs,skips,upper,triples,quads]
}
function position(id){
 if(id<15)return {id,row:-1,finger:7,left:false,x:id-1-(split?0:.5),reach:2.4+(id===6?.85:0)}
 const row=id<29?0:id<42?1:2,col=id-[15,29,42][row]
 const finger=[1,2,3,4,4,7,7,8,9,10,10,10][col]
 const reach=[1,0,1.35][row]+({1:.65,2:.22,9:.22,10:.65}[finger]||0)
              +([4,5].includes(col)?.85:0)+1.5*Math.max(0,col-9)
 return {id,row,finger,left:finger<=4,x:col+(split?0:[0,.25,.75][row]),reach}
}
// Positive for an inward roll, negative for outward, zero for no roll.
function roll(a,b){
 return a.left!==b.left?0:Math.sign((b.finger-a.finger)*(a.left?1:-1))
}
function analyze(layout,[freq,pairs,skips,upper,triples,quads]){
 const n=sum(Object.values(freq)),trans=sum(Object.values(pairs)),chars={},load={}
 const shift={1:0,10:0}
 let left=0,home=0,inward=0,outward=0,startIn=0,startOut=0
 for(const [id,key] of Object.entries(layout)){
  for(const [layer,c] of key.slice(0,2).entries()){
   if(!c||!abc.includes(c))continue
   const p=position(+id),hits=freq[c]||0
   chars[c]={...p,heat:hits,same:0,jump:0,alt:hits*layer,effort:hits*(p.reach+2*layer)}
   add(load,p.finger,hits)
   add(shift,p.left?10:1,upper[c]||0)
   if(p.left)left+=hits
   if(p.row===1)home+=hits
  }
 }
 for(const [ab,num] of Object.entries(pairs)){
  const a=chars[ab[0]],b=chars[ab[1]],dy=Math.abs(a.row-b.row)
  if(a.left===b.left){
   b.effort+=.45*num
   const direction=roll(a,b)
   if(direction>0)inward+=num
   if(direction<0){outward+=num;b.effort+=.60*num}
   if(dy>=2){b.jump+=num;b.effort+=2*num}
   if(a.finger===b.finger&&a.id!==b.id){
    b.same+=num
    b.effort+=num*(9+2*Math.hypot(a.x-b.x,dy))
   }
  }
 }
 for(const [ab,num] of Object.entries(skips)){
  const a=chars[ab[0]],b=chars[ab[1]]
  if(a.finger===b.finger&&a.id!==b.id)b.effort+=num*1.5
 }
 const runs={3:{in:0,out:0,total:0},4:{in:0,out:0,total:0}}
 for(const group of [triples,quads]){
  for(const gram in group){
   const num=group[gram],a=chars[gram[0]],b=chars[gram[1]],c=chars[gram[2]],d=chars[gram[3]]
   const x=roll(a,b),y=roll(b,c),z=d?roll(c,d):0
   const run=runs[gram.length]
   run.total+=num
   if(d&&a.finger===d.finger&&a.id!==d.id)d.effort+=.45*num
   if(x&&y&&(!d||z)){
    const turns=Number(x!==y)+Number(!!d&&y!==z)
    if(x>0)run.in+=num
    else run.out+=num
    if(d)d.effort+=num*(.20*turns+.45*(x<0))
    else c.effort+=num*(.35*turns+.65*(x<0))
   }
   // Each ABAB cancels the later overlapping ABA start, also for longer runs.
   if(a.id===c.id&&x){
    if(!d){
     if(x>0)startIn+=num
     else startOut+=num
    }else if(b.id===d.id){
     if(y>0)startIn-=num
     else startOut-=num
    }
   }
  }
 }
 const deficit=(a,b,t)=>Math.max(0,t*(a+b)-a)**2/Math.max(1,a+b)
 const presses=n+shift[1]+shift[10],work={},targets=[.07,.105,.155,.17,.17,.155,.105,.07]
 let penalty=20*(left/n-.5)**2
 penalty+=(1.2*startOut+30*deficit(inward,outward,.55)+240*deficit(startIn,startOut,.62))/n
 for(const [i,f] of [1,2,3,4,7,8,9,10].entries()){
  work[f]=((load[f]||0)+(shift[f]||0))/presses
  penalty+=70*(work[f]-targets[i])**2
 }
 for(const [little,ring] of [[1,2],[10,9]]){
  const gap=((load[ring]||0)-(load[little]||0))/n
  penalty+=100*Math.max(0,.02-gap)**2+250*Math.max(0,.01-gap+shift[little]/n)**2
 }
 for(const [a,b] of [[2,3],[3,4],[9,8],[8,7]]){
  penalty+=300*Math.max(0,.015+(load[a]-load[b])/n)**2
 }
 for(const c of Object.values(chars)){
  c.effort=(c.effort+c.heat*penalty)*1000/n
 }
 const total=k=>sum(letters.map(c=>chars[c][k]))
 return {layout,chars,load,work,shift,n,trans,inward,outward,startIn,startOut,runs,effort:total('effort')/1000,same:total('same'),jump:total('jump'),alt:total('alt'),home,left}
}
function compute(){
 stats=$('corpus').value==='custom'?count($('input').value):corpora[$('corpus').value]
 const empty=!Object.keys(stats[0]).length
 $('analysis').hidden=empty
 $('empty').hidden=!empty
 if(empty)return
 const target=$(solo?'one':'b').value
 first=solo?null:analyze(layouts[$('a').value],stats)
 last=analyze(layouts[target],stats)
 const a=nameOf($('a').value),b=nameOf(target)
 $('comparison').textContent=solo?b:a+' → '+b
 $('baseMap').textContent=a
 $('nextMap').textContent=b
 $('nextMap').hidden=a===b
 if(a===b)baseMap=false
 $('count').textContent=fmt(last.n)+' літер · '+fmt(last.trans)+' переходів'
 $('ansi').setAttribute('aria-pressed',!split)
 $('split').setAttribute('aria-pressed',split)
 const rows=[['effort','Зусилля'],['same','Один палець'],['jump','Стрибки'],['alt','AltGr'],['home','Середній ряд'],['left','Ліва рука'],
  ['inward','Рухи всередину'],['outward','Рухи назовні'],['startIn','Повернення зі стартом усередину'],['startOut','Повернення зі стартом назовні']]
 const val=(d,k)=>k==='effort'?fmt(d[k],3):fmt(d[k])
 $('stats').innerHTML=rows.slice(0,4).map(([k,title])=>{
   if(solo)return '<div><small>'+title+'</small><div><b>'+val(last,k)+'</b></div></div>'
   const delta=last[k]-first[k],change=first[k]?signed(100*delta/first[k],1)+'%':signed(delta)
   return '<div><small>'+title+'</small><div><b>'+val(last,k)+'</b> '+(Math.abs(delta)>1e-8?'<em class="'+(delta>0?'bad':'')+'">'+change+'</em>':'')+'</div><span>Було '+val(first,k)+'</span></div>'
 }).join('')
 const rate=(d,k)=>{
  const den=['inward','outward'].includes(k)?d.inward+d.outward:
    ['startIn','startOut'].includes(k)?d.startIn+d.startOut:
    ['same','jump'].includes(k)?d.trans:d.n
  return den?fmt(100*d[k]/den,2)+'%':'—'
 }
 const columns=solo?[[b,last]]:[[a,first],[b,last]]
 $('table').innerHTML='<tr><th>Показник</th>'+columns.map(([label])=>'<th>'+label+'</th>').join('')+'</tr>'+rows.map(([k,t])=>
  '<tr><td>'+t+'</td>'+columns.map(([,d])=>'<td>'+(k==='effort'?val(d,k):rate(d,k))+'</td>').join('')+'</tr>').join('')
 for(const size of [3,4]){
  const label=size===3?'Трійки':'Четвірки'
  $('table').insertRow().innerHTML='<td>'+label+' · старт усередину</td>'+columns.map(([,d])=>{
   const r=d.runs[size]
   return '<td>'+(r.in+r.out?fmt(100*r.in/(r.in+r.out),2)+'%':'—')+'</td>'
  }).join('')
 }
 for(const f of [1,2,3,4,7,8,9,10]){
  $('table').insertRow().innerHTML='<td>'+fingers[f]+' (із Shift)</td>'+columns.map(([,d])=>'<td>'+fmt(100*d.work[f],2)+'%</td>').join('')
 }
 const sample=$('custom').hidden?'Її друг каже, що на ґанку є новий телефон.':$('input').value.slice(0,3000)
 $('sample').replaceChildren()
 for(const [label,d] of [['Оригінал',null],...columns]){
  const title=document.createElement('b'),p=document.createElement('p')
  title.textContent=label
  for(const c of sample){
   const item=d?.chars[c.toLowerCase()]
   const base=item?d.layout[item.id][0]:c
   if(item&&base!==c.toLowerCase()){
    const mark=document.createElement('mark')
    mark.textContent=c===c.toUpperCase()?base.toUpperCase():base
    p.append(mark)
   }else p.append(c)
  }
  $('sample').append(title,p)
 }
 selected=null
 draw()
}
const fingers={1:'лівий мізинець',2:'лівий безіменний',3:'лівий середній',4:'лівий вказівний',7:'правий вказівний',8:'правий середній',9:'правий безіменний',10:'правий мізинець'}
// A shared linear scale keeps the same percentage the same colour on both maps.
const palette=[[32,51,73],[27,92,119],[18,124,123],[201,129,48],[241,88,62]]
function heatColor(t){
 const x=t*(palette.length-1),i=Math.min(Math.floor(x),palette.length-2)
 return 'rgb('+palette[i].map((v,j)=>Math.round(v+(palette[i+1][j]-v)*(x-i))).join(',')+')'
}
function draw(){
 const percent=['heat','fingers'].includes(mode),dual=percent&&!solo
 const mapped=!solo&&baseMap?first:last
 const label=nameOf($(solo?'one':baseMap?'a':'b').value)
 $('baseMap').setAttribute('aria-pressed',baseMap)
 $('nextMap').setAttribute('aria-pressed',!baseMap)
 $('basis').hidden=dual
 $('firstPanel').hidden=!dual
 if(!dual)$('firstBoard').replaceChildren()
 $('secondTitle').hidden=!percent
 $('caption').textContent=solo?(captions[mode]||modes[mode][1]):modes[mode][1]+(dual?' Обидві схеми мають спільну шкалу.':' Знак показує різницю між другою та базовою розкладками.')
 for(const button of $('modes').children)button.setAttribute('aria-pressed',button.value===mode)
 const data=dual?[first,last]:[mapped]
 const peak=d=>mode==='fingers'?100*Math.max(...Object.values(d.work)):
  100*Math.max(...Object.values(d.layout).map(key=>sum(key.slice(0,2).map(c=>d.chars[c]?.heat||0))))/d.n
 const max=percent?Math.max(...data.map(peak)):0
 const top=data.some(d=>[6,7,9].some(i=>d.layout[i]))
 const gap=split?105:0
 const xFor=id=>{
  const row=position(+id).row,col=+id<15?id-1:id-[15,29,42][row]
  return col*100+(split?(col>=5?gap:0):[0,0,25,75][row+1])
 }
 const width=100+Math.max(...data.flatMap(d=>Object.keys(d.layout).map(xFor)))
 function render(d,name,board,info,title){
  title.textContent=name+'  ·  Shift лівий '+fmt(d.shift[1])+'  /  правий '+fmt(d.shift[10])
  drawBoard(d,name,board,info,percent,max,top,width,xFor)
 }
 if(dual)render(first,nameOf($('a').value),$('firstBoard'),$('firstInfo'),$('firstTitle'))
 render(dual?last:mapped,dual?nameOf($('b').value):label,$('board'),$('info'),$('secondTitle'))
 if(percent)$('legend').innerHTML='0% <span class="scale"></span> '+fmt(max,2)+'%'
}
function drawBoard(mapped,label,board,info,percent,sharedMax,top,viewWidth,xFor){
 const items={},links={},lines=mode==='bi',absolute=solo||percent
 board.setAttribute('aria-label','Клавіатура '+label)
 for(const [id,[main,alt,shift]] of Object.entries(mapped.layout)){
  const p=position(+id)
  const row=p.row
  const x=xFor(id)
  const y=(row+Number(top))*100
  const chars=[main,alt].filter(c=>c&&abc.includes(c))
  const key={x,y,main,alt,shift,chars,id:+id,amount:0}
  if(chars.length){
   const get=(d,k)=>sum(chars.map(c=>d.chars[c][k]))
   key.hits=get(mapped,'heat')
   key.finger=p.finger
   if(mode==='fingers')key.amount=100*mapped.work[p.finger]
   else if(mode==='heat')key.amount=100*key.hits/mapped.n
   else if(!lines){
    key.old=solo?0:get(first,mode);key.now=get(last,mode);key.amount=key.now-key.old
    if(Math.abs(key.amount)<1e-9)key.amount=0
   }
  }
  items[id]=key
 }
 let edges=[]
 if(lines){
  for(const [ab,num] of Object.entries(stats[1])){
   const a=last.chars[ab[0]].id,b=last.chars[ab[1]].id
   if(a===b||selected&&a!==selected.id&&b!==selected.id)continue
   add(links,[Math.min(a,b),Math.max(a,b)].join('-'),num)
   items[a].amount+=num;items[b].amount+=num
  }
  edges=Object.entries(links).sort((a,b)=>b[1]-a[1]).slice(0,6)
 }
 const keys=Object.values(items),max=sharedMax||Math.max(1e-9,...keys.map(k=>Math.abs(k.amount)))
 const digits=mode==='effort'?2:percent?1:0
 const text=(x,y,t,color,size,anchor='middle')=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" fill="'+color+'" text-anchor="'+anchor+'">'+t+'</text>'
 board.setAttribute('viewBox','-4 -4 '+viewWidth+' '+(top?400:300))
 const result=[]
 for(const k of keys){
  const {x,y,main,alt,shift,id,amount:v}=k
  const active=k.chars.length>0
  const hot=percent&&v/max>.64
  const color=percent?(hot?'#101b27':'white'):absolute?blue:v<0?green:v>0?orange:'#adbed4'
  const intensity=Math.sqrt(Math.abs(v)/max)
  const fill=percent?heatColor(v/max):absolute?'#2177aa':v<0?'#007865':'#ad4922'
  const value=absolute?fmt(v,digits)+(percent?'%':''):signed(v,digits)
  const title=active?k.chars.join(' / ')+' · '+value:''
  result.push('<g transform="translate('+x+' '+y+')" '+(active?'class="key '+(selected?.board===board.id&&selected.id===id?'selected':'')+'" tabindex="0" role="button" aria-label="'+title+'" data-id="'+id+'"':'')+'>',
   '<rect width="92" height="92" rx="13" fill="'+(active?'#273a51':'#1c2b40')+'"/>')
  if(active){
   result.push('<rect width="92" height="92" rx="13" fill="'+fill+'" fill-opacity="'+(percent?1:intensity*.84)+'"/>',
    text(13,45,main,hot?'#101b27':'white',40,'start'),text(80,29,alt,hot?'#182d3a':'#c7f6f0',28,'end'),
    text(46,75,value,color,Math.min(22,136/value.length)))
   if([32,35].includes(id))result.push('<rect x="31" y="84" width="30" height="3" rx="2" fill="#b5c7d9"/>')
  }else result.push(text(40,60,main,'#a4b7ce',39),text(75,32,shift,'#a4b7ce',26))
  result.push('</g>')
 }
 for(const [pair,n] of edges){
  const [a,b]=pair.split('-').map(id=>items[id])
  const x=a.x+46,y=a.y+50,u=b.x+46,v=b.y+50
  const width=2+6*n/edges[0][1]
  result.push('<path pointer-events="none" d="M'+x+' '+y+' Q '+((x+u)/2)+' '+((y+v)/2-53)+' '+u+' '+v+'" fill="none" stroke="#ffdb83" opacity=".85" stroke-linecap="round" stroke-width="'+width+'"/>')
 }
 board.innerHTML=result.join('')
 const current=()=>selected?.board===board.id?selected.id:null
 function show(k){
  if(!k){
   info.textContent=lines?(edges.map(([ab,n])=>ab.split('-').map(i=>items[i].chars.join('/')).join(' ↔ ')+' · '+fmt(n)).join('    ')||'Немає переходів між клавішами'):'Наведи курсор або торкнися клавіші, щоб побачити деталі.'
   return
  }
  const extra=absolute?fmt(k.amount,digits)+(percent?'%':''):fmt(k.old,digits)+' → '+fmt(k.now,digits)+' ('+signed(k.amount,digits)+')'
  info.textContent=k.chars.join(' / ')+'  ·  '+fingers[k.finger]+'  ·  '+fmt(k.hits)+' натискань  ·  '+modes[mode][0]+'  '+extra
 }
 show(lines?null:items[current()])
 for(const g of board.querySelectorAll('.key')){
  const id=+g.dataset.id
  g.onmouseenter=g.onfocus=()=>show(items[id])
  g.onmouseleave=g.onblur=()=>show(lines?null:items[current()])
  g.onclick=()=>{selected=current()===id?null:{id,board:board.id};draw()}
  g.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();g.onclick();board.querySelector('[data-id="'+id+'"]').focus()}}
 }
 if(percent)return
 const legends=absolute?[[blue,lines?'Сусідства клавіш':percent?'Частка літер':mode==='effort'?'Зусилля на 1 000 літер':mode==='alt'?'Натискання AltGr':'Кількість переходів'],...(lines?[['#ffdb83','До 6 найчастіших пар']]:[])]:[[green,'− Менше'],[orange,'+ Більше']]
 $('legend').innerHTML=legends.map(([c,t])=>'<span><i style="background:'+c+'"></i>'+t+'</span>').join('')
}
// JS enumerates numeric property names first. Sort version numbers explicitly.
const historyOrder=['ytsuken',...Object.keys(layouts).filter(id=>id!=='ytsuken')
 .sort((a,b)=>a.localeCompare(b,'en',{numeric:true}))]
// The first eight versions precede both named series.
historyOrder.sort((a,b)=>series(a)-series(b))
function series(id){
 return id==='ytsuken'?0:/^\d+$/.test(id)?1:id.startsWith('1g')?2:3
}
for(const id of ['a','b','one']){
 for(const key of [...historyOrder].reverse())$(id).add(new Option(nameOf(key),key))
 $(id).value=id==='a'?'ytsuken':'2a11'
 $(id).onchange=compute
}
for(const key of historyOrder){
 const link=document.createElement('button')
 link.textContent=nameOf(key)
 link.onclick=()=>{
  $('catalog').open=false
  $('one').value=key
  changeView(true)
 }
 $('history').append(link)
}
$('baseMap').onclick=()=>{baseMap=true;selected=null;draw()}
$('nextMap').onclick=()=>{baseMap=false;selected=null;draw()}
$('swap').onclick=()=>{const a=$('a'),b=$('b');[a.value,b.value]=[b.value,a.value];compute()}
$('corpus').onchange=()=>{$('custom').hidden=$('corpus').value!=='custom';compute();if(!$('custom').hidden)$('input').focus()}
$('zoom').onclick=()=>{
 const large=$('board').classList.toggle('large')
 $('firstBoard').classList.toggle('large',large)
 $('zoom').setAttribute('aria-pressed',large)
 $('zoom').textContent=large?'1×':'2×'
 $('firstBoard').classList.toggle('large',large)
 $('zoom').setAttribute('aria-label',large?'Зменшити клавіші':'Збільшити клавіші')
}
let timer
$('input').oninput=()=>{clearTimeout(timer);timer=setTimeout(compute,160)}
function changeView(single){
 solo=single
 document.body.classList.toggle('solo',solo)
 $('compare').setAttribute('aria-pressed',!solo)
 $('solo').setAttribute('aria-pressed',solo)
 const group=solo?'solo':'compare'
 mode=activeMode[group]
 $('modes').replaceChildren()
 for(const key of solo?singleModes:compareModes){
  const button=document.createElement('button')
  button.textContent=modes[key][0]
  button.value=key
  button.onclick=()=>{activeMode[group]=mode=key;selected=null;draw()}
  $('modes').append(button)
 }
 compute()
}
$('compare').onclick=()=>changeView(false)
$('solo').onclick=()=>{
 if(!solo){
  $('one').value=$(['heat','fingers'].includes(mode)?'b':baseMap?'a':'b').value
  if(['heat','fingers'].includes(mode))activeMode.solo=mode
 }
 changeView(true)
}
$('ansi').onclick=()=>{split=false;compute()}
$('split').onclick=()=>{split=true;compute()}
if(location.hash==='#heat'){
 $('a').value='2a11'
 $('b').value='2a12'
 activeMode.compare='heat'
}
if(location.hash==='#rolls'){
 $('a').value='2a12'
 $('b').value='2a13'
 activeMode.compare='fingers'
 $('results').open=true
}
if(location.hash==='#2a14'){
 $('a').value='2a13'
 $('b').value='2a14'
 activeMode.compare='heat'
}
changeView(false)
