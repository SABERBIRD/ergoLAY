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
const compareModes=['same','effort','jump','alt']
const singleModes=['bi','heat','fingers',...compareModes]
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
 heat:['Частота','Частка всіх натискань літер на цій клавіші.'],
 fingers:['Пальці','Частка літер на кожному пальці. Колір спільний для всіх його клавіш.'],
 alt:['AltGr','Зміна кількості літер, для яких потрібен AltGr.'],
 bi:['Біграми','Лінії показують найчастіші переходи між клавішами в обох напрямках. Вибери клавішу, щоб побачити її зв’язки.']
}
function count(text){
 const freq={},pairs={},skips={}
 for(const [word] of text.toLowerCase().matchAll(new RegExp('['+abc+']+','g'))){
  for(let j=0;j<word.length;j++){
   add(freq,word[j])
   if(j)add(pairs,word[j-1]+word[j])
   if(j>1)add(skips,word[j-2]+word[j])
  }
 }
 return [freq,pairs,skips]
}
function position(id){
 if(id<15)return {id,row:-1,finger:7,left:false,x:id-1-(split?0:.5),reach:2.4+(id===6?.85:0)}
 const row=id<29?0:id<42?1:2,col=id-[15,29,42][row]
 const finger=[1,2,3,4,4,7,7,8,9,10,10,10][col]
 const reach=[1,0,1.35][row]+({1:.65,2:.22,9:.22,10:.65}[finger]||0)
              +([4,5].includes(col)?.85:0)+1.5*Math.max(0,col-9)
 return {id,row,finger,left:finger<=4,x:col+(split?0:[0,.25,.75][row]),reach}
}
function analyze(layout,[freq,pairs,skips]){
 const n=sum(Object.values(freq)),trans=sum(Object.values(pairs)),chars={},load={}
 let left=0,home=0
 for(const [id,key] of Object.entries(layout)){
  for(const [layer,c] of key.slice(0,2).entries()){
   if(!c||!abc.includes(c))continue
   const p=position(+id),hits=freq[c]||0
   chars[c]={...p,heat:hits,same:0,jump:0,alt:hits*layer,effort:hits*(p.reach+2*layer)}
   add(load,p.finger,hits)
   if(p.left)left+=hits
   if(p.row===1)home+=hits
  }
 }
 for(const [ab,num] of Object.entries(pairs)){
  const a=chars[ab[0]],b=chars[ab[1]],dy=Math.abs(a.row-b.row)
  if(a.left===b.left){
   b.effort+=.45*num
   if(dy>=2){b.jump+=num;b.effort+=2*num}
   if(a.finger===b.finger&&a.id!==b.id){
    b.same+=num
    b.effort+=num*(5+2*Math.hypot(a.x-b.x,dy))
   }
  }
 }
 for(const [ab,num] of Object.entries(skips)){
  const a=chars[ab[0]],b=chars[ab[1]]
  if(a.finger===b.finger&&a.id!==b.id)b.effort+=num*1.5
 }
 const limits={1:.1,2:.14,3:.18,4:.22,7:.22,8:.18,9:.14,10:.1}
 for(const c of Object.values(chars)){
  const share=load[c.finger]/n
  c.effort+=c.heat*(20*(left/n-.5)**2+35*Math.max(0,share-limits[c.finger])**2/(share||1))
  c.effort*=1000/n
 }
 const total=k=>sum(letters.map(c=>chars[c][k]))
 return {layout,chars,load,n,trans,effort:total('effort')/1000,same:total('same'),jump:total('jump'),alt:total('alt'),home,left}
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
 const rows=[['effort','Зусилля'],['same','Один палець'],['jump','Стрибки'],['alt','AltGr'],['home','Середній ряд'],['left','Ліва рука']]
 const val=(d,k)=>k==='effort'?fmt(d[k],3):fmt(d[k])
 $('stats').innerHTML=rows.slice(0,4).map(([k,title])=>{
   if(solo)return '<div><small>'+title+'</small><div><b>'+val(last,k)+'</b></div></div>'
   const delta=last[k]-first[k],change=first[k]?signed(100*delta/first[k],1)+'%':signed(delta)
   return '<div><small>'+title+'</small><div><b>'+val(last,k)+'</b> '+(Math.abs(delta)>1e-8?'<em class="'+(delta>0?'bad':'')+'">'+change+'</em>':'')+'</div><span>Було '+val(first,k)+'</span></div>'
 }).join('')
 const rate=(d,k)=>{
  const den=['same','jump'].includes(k)?d.trans:d.n
  return den?fmt(100*d[k]/den,2)+'%':'—'
 }
 const columns=solo?[[b,last]]:[[a,first],[b,last]]
 $('table').innerHTML='<tr><th>Показник</th>'+columns.map(([label])=>'<th>'+label+'</th>').join('')+'</tr>'+rows.map(([k,t])=>
  '<tr><td>'+t+'</td>'+columns.map(([,d])=>'<td>'+(k==='effort'?val(d,k):rate(d,k))+'</td>').join('')+'</tr>').join('')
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
function draw(){
 const mapped=!solo&&baseMap?first:last
 const label=nameOf($(solo?'one':baseMap?'a':'b').value)
 const board=$('board'),items={},links={},top=[6,7,9].some(i=>mapped.layout[i])
 board.setAttribute('aria-label','Клавіатура '+label)
 $('baseMap').setAttribute('aria-pressed',baseMap)
 $('nextMap').setAttribute('aria-pressed',!baseMap)
 const gap=split?105:0
 const lines=mode==='bi',absolute=solo,percent=['heat','fingers'].includes(mode)
 $('caption').textContent=solo?(captions[mode]||modes[mode][1]):modes[mode][1]+' Знак показує різницю між другою та базовою розкладками.'
 for(const button of $('modes').children)button.setAttribute('aria-pressed',button.value===mode)
 for(const [id,[main,alt,shift]] of Object.entries(mapped.layout)){
  const p=position(+id)
  const row=p.row
  const col=+id<15?id-1:id-[15,29,42][row]
  const x=col*100+(split?(col>=5?gap:0):[0,0,25,75][row+1])
  const y=(row+Number(top))*100
  const chars=[main,alt].filter(c=>c&&abc.includes(c))
  const key={x,y,main,alt,shift,chars,id:+id,amount:0}
  if(chars.length){
   const get=(d,k)=>sum(chars.map(c=>d.chars[c][k]))
   key.hits=get(mapped,'heat')
   key.finger=p.finger
   if(mode==='fingers')key.amount=100*last.load[p.finger]/last.n
   else if(mode==='heat')key.amount=100*key.hits/last.n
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
   if(a===b||selected&&a!==selected&&b!==selected)continue
   add(links,[Math.min(a,b),Math.max(a,b)].join('-'),num)
   items[a].amount+=num;items[b].amount+=num
  }
  edges=Object.entries(links).sort((a,b)=>b[1]-a[1]).slice(0,6)
 }
 const keys=Object.values(items),max=Math.max(1e-9,...keys.map(k=>Math.abs(k.amount)))
 const digits=mode==='effort'?2:percent?1:0
 const text=(x,y,t,color,size,anchor='middle')=>'<text x="'+x+'" y="'+y+'" font-size="'+size+'" fill="'+color+'" text-anchor="'+anchor+'">'+t+'</text>'
 const viewWidth=Math.max(...keys.map(k=>k.x))+100
 board.setAttribute('viewBox','-4 -4 '+viewWidth+' '+(top?400:300))
 const result=[]
 for(const k of keys){
  const {x,y,main,alt,shift,id,amount:v}=k
  const active=k.chars.length>0
  const color=absolute?blue:v<0?green:v>0?orange:'#adbed4'
  const intensity=Math.sqrt(Math.abs(v)/max)
  const fill=absolute?'#2177aa':v<0?'#007865':'#ad4922'
  const value=absolute?fmt(v,digits)+(percent?'%':''):signed(v,digits)
  const title=active?k.chars.join(' / ')+' · '+value:''
  result.push('<g transform="translate('+x+' '+y+')" '+(active?'class="key '+(selected===id?'selected':'')+'" tabindex="0" role="button" aria-label="'+title+'" data-id="'+id+'"':'')+'>',
   '<rect width="92" height="92" rx="13" fill="'+(active?'#273a51':'#1c2b40')+'"/>')
  if(active){
   result.push('<rect width="92" height="92" rx="13" fill="'+fill+'" fill-opacity="'+intensity*.84+'"/>',
    text(13,45,main,'white',40,'start'),text(80,29,alt,'#c7f6f0',28,'end'),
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
 const info=$('info')
 function show(k){
  if(!k){
   info.textContent=lines?(edges.map(([ab,n])=>ab.split('-').map(i=>items[i].chars.join('/')).join(' ↔ ')+' · '+fmt(n)).join('    ')||'Немає переходів між клавішами'):'Наведи курсор або торкнися клавіші, щоб побачити деталі.'
   return
  }
  const extra=absolute?fmt(k.amount,digits)+(percent?'%':''):fmt(k.old,digits)+' → '+fmt(k.now,digits)+' ('+signed(k.amount,digits)+')'
  info.textContent=k.chars.join(' / ')+'  ·  '+fingers[k.finger]+'  ·  '+fmt(k.hits)+' натискань  ·  '+modes[mode][0]+'  '+extra
 }
 show(lines?null:items[selected])
 for(const g of board.querySelectorAll('.key')){
  const id=+g.dataset.id
  g.onmouseenter=g.onfocus=()=>show(items[id])
  g.onmouseleave=g.onblur=()=>show(lines?null:items[selected])
  g.onclick=()=>{selected=selected===id?null:id;draw()}
  g.onkeydown=e=>{if(['Enter',' '].includes(e.key)){e.preventDefault();g.onclick();board.querySelector('[data-id="'+id+'"]').focus()}}
 }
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
 $('zoom').setAttribute('aria-pressed',large)
 $('zoom').textContent=large?'1×':'2×'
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
 if(!solo)$('one').value=$(baseMap?'a':'b').value
 changeView(true)
}
$('ansi').onclick=()=>{split=false;compute()}
$('split').onclick=()=>{split=true;compute()}
changeView(false)
