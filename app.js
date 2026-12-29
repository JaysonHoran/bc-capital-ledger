'use strict';
(() => {
const $=id=>document.getElementById(id), esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const fmt=(x,signed=false)=>x==null?'—':(x<0?'−':signed&&x>0?'+':'')+Math.abs(x).toLocaleString('en-CA');
const change=x=>fmt(x,true), bn=x=>'$'+(x/1000).toFixed(3)+' billion';
const cell=v=>'<td>'+v+'</td>', line=(l,v,c='')=>'<div class="'+c+'"><dt>'+l+'</dt><dd>'+v+'</dd></div>';
const opt=(el,l,v)=>el.add(new Option(l,v));
const fields=['Cost to date','Remaining estimate','Anticipated total','Internal / borrowing','P3 liability','Federal','Other'];
const sources=ledger.reports.map(([q,title,date,cut,url,totals,pages],i)=>{
 const year=q.slice(1,5),label=q[0]==='Y'?year+' review':q[0]==='B'?'Budget '+year:q[0]==='U'?'Sept 2017 update':title.startsWith('Fall')?'Fall '+year:year+(q.length===6?' Q2':' Q1');
 return {q,i,label,date,cut,url,title,totals,pages,byId:new Map()};
});
const report=new Map(sources.map(s=>[s.q,s])), projects=new Map();
for(const [q,id,name,raw,sector,page,finish,...amt] of ledger.observations){
 const s=report.get(q),r={s,id,name,raw,sector,page,finish,amt};
 s.byId.set(id,r);
 if(!projects.has(id))projects.set(id,{name,id,rows:[]});
 projects.get(id).rows.push(r);
}
const alpha=[...projects.values()].sort((a,b)=>a.name.localeCompare(b.name,'en-CA'));
const pdf=(s,n,l)=>'<a href="'+esc(s.url)+'#page='+n+'" target="_blank" rel="noreferrer">'+esc(l)+'</a>';
const proj=(id,l)=>'<a href="#'+id+'">'+esc(l)+'</a>';
function csv(name,rows){
 const data=rows.map(row=>row.map(v=>v==null?'':typeof v==='number'?v:'"'+String(v).replaceAll('"','""')+'"').join(',')).join('\r\n')+'\r\n';
 const a=document.createElement('a');
 a.href=URL.createObjectURL(new Blob(['\uFEFF'+data],{type:'text/csv;charset=utf-8'}));
 a.download=name+'.csv';document.body.append(a);a.click();a.remove();
 setTimeout(()=>URL.revokeObjectURL(a.href),30000);
}
function svg(points,hero,selected=points.length-1){
 const dark=hero, W=dark?460:530,H=dark?152:205, pad=dark?41:55, end=W-16;
 const colour=dark?'#ffd087':'#195690',ink=dark?'#d6e8e3':'#425f66';
 const max=Math.max(...points.map(p=>Math.max(p[1],p[2]||0)),1);
 const step=dark?7500:Math.max(1,Math.ceil(max/3/Math.pow(10,Math.max(0,Math.floor(Math.log10(max))-1)))*Math.pow(10,Math.max(0,Math.floor(Math.log10(max))-1)));
 const floor=H-26,x=i=>points.length===1?(end+pad)/2:pad+(end-pad)*i/(points.length-1),y=v=>floor-v/(step*3)*(floor-12);
 let z='<svg viewBox="0 0 '+W+' '+H+'" aria-hidden="true" focusable="false" font-size="13">';
 for(let i=0;i<=3;i++){
  const v=step*i;
  z+='<path d="M'+pad+' '+y(v)+'H'+end+'" stroke="'+ink+'" opacity=".23"/><text x="'+(pad-7)+'" y="'+(y(v)+4)+'" text-anchor="end" fill="'+ink+'">'+(dark?v/1000:fmt(v))+'</text>';
 }
 for(const i of new Set([0,...(points.length>7?[Math.floor((points.length-1)/2)]:[]),points.length-1])){
  z+='<text x="'+x(i)+'" y="'+(H-5)+'" fill="'+ink+'" text-anchor="'+(points.length===1?'middle':i===0?'start':i===points.length-1?'end':'middle')+'">'+esc(points[i][0])+'</text>';
 }
 const path=j=>points.map((p,i)=>(i?'L':'M')+x(i).toFixed(2)+' '+y(p[j]).toFixed(2)).join(' ');
 z+='<path d="'+path(1)+' L'+x(points.length-1)+' '+floor+' H'+x(0)+' Z" fill="'+colour+'" opacity=".09"/>';
 for(const col of (dark?[1]:[1,2])){
  const c=col===1?colour:'#a25a1a';
  z+='<path d="'+path(col)+'" fill="none" stroke="'+c+'" stroke-width="2.7" stroke-linejoin="round" '+(col===2?'stroke-dasharray="5 3"':'')+'/>';
  z+='<circle cx="'+x(selected)+'" cy="'+y(points[selected][col])+'" r="4.5" fill="'+c+'" stroke="'+(dark?'#113a39':'white')+'" stroke-width="1.4"/>';
 }
 if(!dark)z+='<path d="M'+x(selected)+' 10V'+floor+'" stroke="'+ink+'" opacity=".6"/>';
 return z+'</svg>';
}
const cum=[0];
for(let i=1;i<sources.length;i++){
 let n=cum.at(-1);
 for(const [id,r] of sources[i].byId){
  const prev=sources[i-1].byId.get(id);
  if(prev)n+=r.amt[2]-prev.amt[2];
 }
 cum.push(n);
}
const pathNames=['Two endpoints only','Eleven annual budgets','All reports to Budget 2026','All reports to September 2026','All reports to December 2026'];
pathNames.forEach((s,i)=>opt($('path'),s,i));
function bridge(){
 const [,n,u,plus,minus,net,added,removed,resid,v]=ledger.comparisons[+$('path').value];
 $('bridge').innerHTML=line('Budget 2016',fmt(u))+line('Upward revisions',change(plus))+line('Downward revisions',change(minus))+line('Net revisions',change(net),'focus')+line('Entries added',change(added))+line('Entries removed',change(removed))+line('Unallocated',fmt(resid))+line('Closing total',fmt(v),'focus');
 $('pathNote').textContent=n+' reports · Nominal CAD millions. '+(n===2?'Only six entries matched at both endpoints. Changes to projects that entered later disappear into additions.':'Each pair of successive lists contributes its changes. The result includes changes in scope.');
}
$('path').onchange=bridge;
const buttons=['budget','q1','fall'];
function opening(index){
 buttons.forEach((id,i)=>$(id).setAttribute('aria-pressed',String(index===i)));
 const end=[40,42,43][index],sum=cum[end];
 $('headline').textContent=bn(sum);
 $('metric').textContent=(end+1)+' reports · Cumulative revisions in CAD billions';
 $('trend').innerHTML=svg(cum.slice(0,end+1).map((v,i)=>[sources[i].q.slice(1,5),v]),true);
 $('context').textContent=['Budget 2026 listed $84.725 billion. The running total of revisions includes changes to projects that later left the list.','The Fraser River Tunnel estimate rose by $4.344 billion between the year-end review and the first quarterly report.','Net revisions rose by another $48 million, even as the total on the list fell by $2.330 billion.'][index];
 $('brief-link').hidden=index!==2;
 $('path').value=index+2;bridge();
}
buttons.forEach((id,i)=>$(id).onclick=()=>opening(i));
const choices=[['Penticton patient care tower',-13],['Abbotsford courthouse',-5],['Royal Inland patient care tower',0],['Highway 1 site preparation and corridor',2551]];
$('choices').innerHTML=choices.map(([k,v],i)=>'<label><input type="checkbox" id="map'+i+'">'+k+' ('+change(v)+')</label>').join('');
function bounds(){
 const n=choices.reduce((v,[k,x],i)=>v+($('map'+i).checked?x:0),0);
 $('bounds').innerHTML=line('Separate rows','16,948')+line('Your adjustment',change(n))+line('Your net revisions',fmt(16948+n),'focus')+line('Lowest across 16 choices','16,930')+line('Highest','19,499');
}
$('choices').onchange=bounds;
$('savemap').onclick=()=>{
 const code=Array.from('PARH',(key,i)=>$('map'+i).checked?key:'-').join('');
 const data=[['Ending report','Map','Penticton','Abbotsford','Royal Inland','Highway 1','Opening CAD millions','Net revisions','Additions','Removals (signed)','Residual','Closing','Reports']];
 for(const r of ledger.maps.filter(row=>row.map===code)){
  const s=report.get(r.end);
  data.push([s.title,code,...Array.from(code,c=>c==='-'?'Keep separate':'Combine'),sources[0].totals[2],+r.net_revisions,+r.added,+r.removed_signed,+r.residual,s.totals[2],s.i+1]);
 }
 csv('BC-reconciliation-'+code,data);
};
const pick=$('pick'),find=$('find'),at=$('at'),edition=$('edition');
const keys=['name','sector','last','cost','diff','trend'];
const headings=['Project or program','Sector','Last report','Estimate','Change','History'];
const per=30, pickSector=(s)=>s.startsWith('Transportation')?'Transportation':s.startsWith('Other ')?'Other':s;
const sizeNames=['','Under $100m','$100m–499m','$500m–999m','$1bn and over'];
const norm=s=>s.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/[^\p{L}\p{N}]/gu,'');
const reportOptions=sources.slice().reverse();
reportOptions.forEach(s=>opt(edition,s.label+(s.i===43?' · Latest':''),s.q));
for(const p of alpha)opt(pick,p.name,p.id);
pick.onchange=()=>{location.hash=pick.value};
$('copy').onclick=async()=>{
 const url='https://jaysonhoran.github.io/bc-capital-ledger/'+$('perma').hash;
 try{await navigator.clipboard.writeText(url);$('copy').textContent='Copied';setTimeout(()=>$('copy').textContent='Copy link',1800)}
 catch{window.prompt('Copy the link to this report',url)}
};
const sectors=new Set();
for(const p of alpha){
 let last='';
 p.tokens=[...new Set([p.name,p.id,...p.rows.map(r=>r.raw)].map(norm))];
 p.rows.forEach((r,i)=>{
  if(r.sector!=='Adjusted timelines')last=pickSector(r.sector);
  r.group=last||r.sector;
  sectors.add(r.group);r.index=i;
 });
}
for(const [j,k] of keys.entries()){
 if(k==='trend')continue;
 for(const v of ['','-'])opt($('sort'),headings[j]+(j===2?(v?' · newest':' · oldest'):j<2?(v?' Z–A':' A–Z'):(v?' ↓':' ↑')),v+k);
}
let facet='',page=1,sort='-cost',results=[],back='#fiscal',scrollYBefore=0,lastVisited='',activePane='';
function path(){
 const p=new URLSearchParams();
 for(const [k,v] of Object.entries({q:find.value,sector:facet,report:edition.value,cost:$('size').value,change:$('revision').value,sort:sort==='-cost'?'':sort,page:page>1?page:''}))if(v)p.set(k,v);
 return '#fiscal'+(p.size?'?'+p:'');
}
function replace(hash){
 if(location.hash!==hash)history.replaceState(null,'',hash);
}
function spark(rows){
 const vals=rows.map(r=>r.amt[2]),hi=Math.max(...vals),lo=Math.min(...vals),n=vals.length;
 const x=i=>n===1?43:2+82*i/(n-1),y=v=>hi===lo?13:22-18*(v-lo)/(hi-lo);
 const points=vals.map((v,i)=>x(i).toFixed(1)+','+y(v).toFixed(1)).join(' ');
 return '<svg viewBox="0 0 88 26" aria-hidden="true" class="spark'+(lo===hi?' flat':'')+'"><polyline points="'+points+'"/><circle cx="'+x(n-1)+'" cy="'+y(vals.at(-1))+'" r="2.5"/></svg>';
}
function render(reset=true){
 if(reset)page=1;
 const tokens=tokensOf(find.value),ed=report.get(edition.value);
 const counts={'':0},vis=[];
 for(const p of alpha){
  const r=ed?ed.byId.get(p.id):p.rows.at(-1);
  if(!r||!tokens.every(t=>p.tokens.some(s=>s.includes(t))))continue;
  const cost=r.amt[2],diff=r.index?cost-p.rows[0].amt[2]:null;
  const size=cost<100?1:cost<500?2:cost<1000?3:4;
  const sign=diff===null?'one':diff===0?'same':diff>0?'up':'down';
  if($('size').value&&+$('size').value!==size||$('revision').value&&$('revision').value!==sign)continue;
  counts['']++;counts[r.group]=(counts[r.group]||0)+1;
  if(!facet||r.group===facet)vis.push({p,r,name:p.name,cost,diff,sector:r.group,last:r.s.i});
 }
 const desc=sort.startsWith('-'),field=sort.replace('-','');
 vis.sort((a,b)=>{
  const u=a[field],v=b[field];
  const result=typeof u==='string'?u.localeCompare(v,'en-CA'):u-v;
  return (u===null)-(v===null)||result*(desc?-1:1)||a.name.localeCompare(b.name);
 });
 results=vis;crossSearch();
 const n=vis.length,total=Math.ceil(n/per);
 page=Math.max(1,Math.min(total,page));
 const start=(page-1)*per;
 const chosen=document.activeElement?.dataset?.sector;
 $('sectors').innerHTML=['',...[...sectors].sort()].map(k=>'<button data-sector="'+esc(k)+'" aria-pressed="'+(facet===k)+'">'+esc(k||'All sectors')+'<span>'+fmt(counts[k]||0)+'</span></button>').join('');
 if(chosen!==undefined)$('sectors').querySelector('[data-sector="'+chosen+'"]')?.focus({preventScroll:true});
 $('sort').value=sort;
 $('count').textContent=n?(start+1)+'–'+Math.min(n,start+per)+' of '+n+(n===1?' entry':' entries'):'0 entries';
 $('active').innerHTML=[[facet,'sector'],[sizeNames[$('size').value],'size'],[$('revision').value?$('revision').selectedOptions[0].textContent:'','revision']].filter(([v])=>v).map(([v,k])=>'<button data-remove="'+k+'">'+esc(v)+' ×</button>').join('');
 $('filterBtn').textContent='Filters'+($('active').childElementCount?' ('+$('active').childElementCount+')':'');
 $('headings').innerHTML=keys.map((k,j)=>{
  const attr=k===field?' aria-sort="'+(desc?'descending':'ascending')+'"':'';
  const label=(j===2&&ed)?'Report':headings[j];
  return '<th scope="col"'+attr+'>'+(j===5?label:'<button data-sort="'+k+'">'+label+' <span aria-hidden="true">'+(attr?(desc?'↓':'↑'):'↕')+'</span></button>')+'</th>';
 }).join('');
 $('records').innerHTML=vis.slice(start,start+per).map(({p,r,sector,cost,diff})=>{
  const shown=r.index+1,older=p.rows.slice(0,shown);
  const href='#'+p.id+(ed?'?at='+ed.q:'');
  const alias=ed&&r.raw!==p.name?r.raw:tokens.length&&!tokens.every(t=>norm(p.name).includes(t))?p.rows.find(x=>tokens.every(t=>norm(x.raw).includes(t)))?.raw:'';
  const linked='<a href="'+href+'">'+esc(p.name)+'</a>';
  const note=(alias&&alias!==p.name)?'<small>'+esc(alias)+'</small>':'';
  const history=older.length+' report'+(shown===1?'':'s');
  return '<tr><th scope="row">'+linked+note+'<small class="mini">'+esc(sector)+' · '+r.s.label+'</small></th>'+cell(esc(sector))+cell(r.s.label)+cell(fmt(cost))+'<td class="'+(diff?'changed':'')+'">'+change(diff)+'</td><td title="'+history+'">'+spark(older)+'<span class="sr">'+history+'</span></td></tr>';
 }).join('');
 $('empty').hidden=!!n;$('list').hidden=!n;$('resultCsv').disabled=!n;
 $('pagination').hidden=total<=1;$('prev').disabled=page===1;$('next').disabled=page===total;
 $('pages').textContent='Page '+page+' of '+total;
 back=path();
 if(activePane==='fiscal'&&(location.hash||back!=='#fiscal'))replace(back);
}
$('resultCsv').onclick=()=>csv('BC-directory-'+(edition.value||'all'),[
 ['ID','Project or program','Source name','Source sector','First report','Displayed report','Costs through','Estimated finish','Initial estimate CAD millions','Estimate CAD millions','Change CAD millions','Observations to date','Source page','Record'],
 ...results.map(({p,r,cost,diff})=>[p.id,p.name,r.raw,r.sector,p.rows[0].s.title,r.s.title,r.s.cut,r.finish,p.rows[0].amt[2],cost,diff,r.index+1,r.s.url+'#page='+r.page,'https://jaysonhoran.github.io/bc-capital-ledger/#'+p.id+'?at='+r.s.q])]);
function restore(q){
 find.value=q.get('q')||'';
 for(const [id,key] of [['edition','report'],['size','cost'],['revision','change'],['sort','sort']]){
  const el=$(id);el.value=q.get(key)||'';
  if(el.selectedIndex<0)el.value=id==='sort'?'-cost':'';
 }
 sort=$('sort').value;facet=sectors.has(q.get('sector'))?q.get('sector'):'';
 page=Math.max(1,parseInt(q.get('page'),10)||1);
 render(false);
}
$('sectors').onclick=e=>{
 const b=e.target.closest('button');if(!b)return;
 facet=b.dataset.sector;render();
};
$('active').onclick=e=>{
 const k=e.target.dataset.remove;if(!k)return;
 if(k==='sector')facet='';else $(k).value='';render();
};
$('clear').onclick=$('again').onclick=()=>{restore(new URLSearchParams());find.focus()};
$('filterBtn').onclick=()=>{
 const open=$('refine').classList.toggle('open');
 $('filterBtn').setAttribute('aria-expanded',String(open));
};
$('headings').onclick=e=>{
 const key=e.target.closest('button')?.dataset.sort;if(!key)return;
 sort=key===sort?'-'+key:sort==='-'+key?key:keys.indexOf(key)>1?'-'+key:key;
 render();$('headings').querySelector('[data-sort="'+key+'"]').focus({preventScroll:true});
};
$('sort').onchange=()=>{sort=$('sort').value;render()};
find.oninput=edition.onchange=$('size').onchange=$('revision').onchange=()=>render();
for(const id of ['prev','next'])$(id).onclick=()=>{
 page+=id==='prev'?-1:1;render(false);
 $('records').querySelector('a').focus({preventScroll:true});$('main').scrollIntoView();
};
document.addEventListener('keydown',e=>{
 if(['projects','fiscal','inventory'].includes(activePane)&&e.key==='/'&&!e.ctrlKey&&!e.altKey&&!e.metaKey&&!e.target.matches('input,select,textarea')){
  e.preventDefault();const box=activePane==='projects'?$('dSearch'):activePane==='inventory'?$('mQuery'):find;box.focus();box.select();
 }
});
let restoring=false;
function show(){
 const {id,name,rows}=projects.get(pick.value);
 $('name').textContent=name;$('perma').href='#'+id;
 at.max=rows.length-1;at.value=at.max;at.disabled=rows.length===1;
 $('history').innerHTML=rows.map(r=>'<tr><th scope="row">'+pdf(r.s,r.page,r.s.label)+(r.raw===name?'':'<small>'+esc(r.raw)+'</small>')+'</th>'+cell(esc(r.finish||'—'))+r.amt.map(v=>cell(fmt(v))).join('')+'</tr>').join('');
 $('notes').innerHTML=ledger.events.filter(e=>e.project===id).sort((a,b)=>report.get(a.report).i-report.get(b.report).i).map(e=>'<p>'+pdf(report.get(e.report),e.page,report.get(e.report).label+' · p. '+e.page)+' &nbsp;'+esc(e.note)+'</p>').join('');
 const moves=rows.slice(1).map((r,k)=>[r.amt[2]-rows[k].amt[2],k+1]).filter(([d,i])=>d&&rows[i].s.i===rows[i-1].s.i+1);
 const top=moves.sort((a,b)=>Math.abs(b[0])-Math.abs(a[0]))[0];
 $('big').replaceChildren();
 if(top){
  const [d,i]=top,a=rows[i-1],b=rows[i];
  $('big').innerHTML='<p><strong>Largest revision</strong> &nbsp;'+change(d)+' million CAD, from '+pdf(a.s,a.page,a.s.label)+' to '+pdf(b.s,b.page,b.s.label)+'. &nbsp;<button type="button" class="text" id="jump">Show this change</button></p>';
  $('jump').onclick=()=>{at.value=i;draw();at.focus()};
 }
 $('legend').textContent='Total estimate (solid) and cost to date (dashed) · CAD millions';
 draw();
}
function draw(){
 const rows=projects.get(pick.value).rows,n=+at.value,r=rows[n];
 const key='#'+pick.value+(n===rows.length-1?'':'?at='+r.s.q);
 $('perma').href=key;fiscalReference(r);
 if(activePane==='detail'&&location.hash.split('?')[0]==='#'+pick.value&&location.hash!==key&&!restoring)replace(key);
 $('trace').innerHTML=svg(rows.map(x=>[x.s.label,x.amt[2],x.amt[0]]),false,n);
 $('atLabel').textContent=r.s.label+' · '+(n+1)+' of '+rows.length;
 at.setAttribute('aria-valuetext',r.s.title);$('when').textContent=r.s.label;
 $('source').innerHTML=pdf(r.s,r.page,'Source · p. '+r.page+' ↗');
 $('detail').innerHTML=line('Completion year',esc(r.finish||'—'))+fields.map((f,i)=>line(f,fmt(r.amt[i]),i===2?'focus':'')).join('');
 $('cutoff').textContent='Costs through '+r.s.cut+' · Published '+r.s.date+'. '+r.sector+'.'+(r.raw!==r.name?' Listed as '+r.raw+'.':'');
}
at.oninput=draw;
$('export').onclick=()=>{
 const {id,rows}=projects.get(pick.value);
 csv(id,[['Report','Published','Cost cutoff','Entry as listed','Sector','Completion year',...fields.map(s=>s+' CAD millions'),'PDF'],...rows.map(r=>[r.s.title,r.s.date,r.s.cut,r.raw,r.sector,r.finish,...r.amt,r.s.url+'#page='+r.page])]);
};
const start=$('start'),end=$('end'),measure=$('measure');
sources.forEach((s,i)=>{
 if(i<sources.length-1)opt(start,s.label,i);
 opt(end,s.label,i);
});
fields.forEach((f,i)=>opt(measure,f,i));
let comparison=[];
function pair(){
 const a=sources[+start.value],j=+measure.value;
 for(const op of end.options)op.disabled=+op.value<=a.i;
 if(+end.value<=a.i)end.value=a.i+1;
 const b=sources[+end.value];
 const rows=[];
 let net=0,added=0,left=0;
 for(const {id,name} of alpha){
  const l=a.byId.get(id),r=b.byId.get(id);
  if(!l&&!r)continue;
  const u=l?.amt[j],v=r?.amt[j],diff=(v??0)-(u??0);
  if(u==null)added+=diff;else if(v==null)left+=diff;else net+=diff;
  const state=x=>!x?'Absent':x.amt[j]==null?'Unpriced':'Reported';
  rows.push({id,name,u,v,diff,ls:state(l),rs:state(r),l,r});
 }
 rows.sort((x,y)=>Math.abs(y.diff)-Math.abs(x.diff)||x.name.localeCompare(y.name));
 const link=r=>r?r.s.url+'#page='+r.page:'';
 comparison=[['Entry','ID','Measure (CAD millions)',a.title,b.title,'Earlier status','Later status','Net contribution','Earlier source','Later source'],...rows.map(r=>[r.name,r.id,fields[j],r.u,r.v,r.ls,r.rs,r.diff,link(r.l),link(r.r)])];
 $('pairs').innerHTML=rows.map(r=>'<tr><th scope="row">'+proj(r.id,r.name)+'</th>'+cell(r.u==null?r.ls:fmt(r.u))+cell(r.v==null?r.rs:fmt(r.v))+cell(change(r.diff))+'</tr>').join('');
 $('pairresult').textContent='Reported change '+change(b.totals[j]-a.totals[j])+' million CAD. Matched amounts '+change(net)+', additions '+change(added)+', removals '+change(left)+', residual '+change(b.totals[j]-a.totals[j]-net-added-left)+'. A row needs a number at both dates to count as matched. Missing amounts stay unpriced.';
}
function alignPair(){
 const a=+start.value;if(+end.value<=a)end.value=a+1;
 pair();replace('#compare?from='+sources[a].q+'&to='+sources[+end.value].q+'&by='+measure.value);
}
start.onchange=end.onchange=measure.onchange=alignPair;
$('savepair').onclick=()=>csv('BC-'+sources[+start.value].q+'-'+sources[+end.value].q+'-'+measure.value,comparison);
function watch(){
 const i=$('rule').selectedIndex,rule=['Remaining','Largest','Last change'][i],r=ledger.picks.filter(v=>v[1]===rule);
 $('rankcap').textContent=['Estimated cost to complete','Total estimate','Absolute change from the last report'][i]+' · CAD millions';
 $('five').innerHTML=r.map(x=>'<tr><th scope="row">'+proj(x[3],x[4])+'</th>'+cell(fmt(x[5]))+'</tr>').join('');
 const tests=ledger.tests.filter(x=>x[2]===rule);
 const sum=j=>tests.reduce((v,x)=>v+x[j],0);
 $('past').textContent='Historical coverage '+(100*sum(6)/sum(5)).toFixed(2)+'% by dollars. The list caught '+sum(8)+' of '+sum(7)+' moves to a later completion year.';
}
$('rule').onchange=watch;
// The inventory uses a separate ID space. Only direct project links can form pairs.
const issues=new Map(inventory.issues.map(([q,cut,sheet,n,p,v,sha,url])=>[q,
 {q,cut,sheet,n,p,v,url,source:sources.find(s=>s.cut===cut)}]));
const histories=new Map(), fiscalLinks=new Map(), mpiLinks=new Map();
for(const [id,label,key,name,type,note] of inventory.links){
 const link={id,label,key,name,type,note};
 for(const [map,k] of [[fiscalLinks,id],[mpiLinks,key]]){
  if(!map.has(k))map.set(k,[]);
  map.get(k).push(link);
 }
}
for(const raw of inventory.rows){
 const row=raw.slice();
 for(const i of inventory.fields)row[i]=inventory.labels[row[i]];
 const [q,key,name,town,region,category,status,cost,p,v,f,m,o,start,finish,num]=row;
 const issue=issues.get(q),links=mpiLinks.get(key)||[];
 const direct=links.find(l=>l.type==='project');
 const fiscal=direct&&issue.source.byId.get(direct.id);
 const gap=cost==null||fiscal?.amt[2]==null?null:Math.round((fiscal.amt[2]-cost)*1000)/1000;
 const r={row,issue,key,name,town,region,category,status,cost,flags:[p,v,f,m,o],start,finish,num,links,fiscal,gap};
 if(!histories.has(key))histories.set(key,{tokens:new Set([String(key),'mpi'+key]),rows:[]});
 const h=histories.get(key);
 h.tokens.add(norm(name));h.tokens.add(norm(town||''));h.rows.push(r);
}
function tokensOf(s){
 const tokens=s.trim().split(/\s+/).map(norm).filter(Boolean);
 for(let i=tokens.length-1;i>0;i--)if(tokens[i].length===1)tokens[i-1]+=tokens.splice(i,1)[0];
 return tokens;
}
const hit=(h,terms)=>terms.every(t=>[...h.tokens].some(v=>v.includes(t)));
const iq=q=>q.slice(0,4)+' '+q.slice(4);
const cross=(el,target,query,n,unit)=>{
 el.href='#'+target+(query?'?q='+encodeURIComponent(query):'');
 el.textContent=fmt(n)+' '+unit+(n===1?'':unit.endsWith('match')?'es':'s')+' →';
};
function crossSearch(){
 const terms=tokensOf(find.value);
 cross($('searchAcross'),'inventory',find.value,[...histories.values()].filter(h=>hit(h,terms)).length,
    terms.length?'match':'record');
}
const mFields={q:'mQuery',issue:'mIssue',fund:'mFund',region:'mRegion',category:'mCategory',status:'mStatus',link:'mLink',sort:'mSort'};
for(const [key,id] of Object.entries(mFields)){
 $(id)[key==='q'?'oninput':'onchange']=()=>mRender(1);
}
for(const [id,field] of [['mRegion','region'],['mCategory','category'],['mStatus','status']]){
 const values=new Set();
 for(const h of histories.values())for(const r of h.rows)if(r[field])values.add(r[field].replace('Residential Commercial','Residential/Commercial'));
 for(const v of [...values].sort())opt($(id),v,v);
}
for(const i of [...issues.values()].reverse())opt($('mIssue'),iq(i.q),i.q);
const workbook=(i,l)=>'<a href="'+esc(i.url)+'" title="'+esc(i.sheet)+' · Excel workbook" target="_blank" rel="noreferrer">'+esc(l)+'</a>';
$('mRegister').innerHTML=[...issues.values()].reverse().map(i=>'<tr><th scope="row"><a href="#inventory?issue='+i.q+'">'+iq(i.q)+'</a></th>'+
 cell(fmt(i.n))+cell(fmt(i.p))+cell(fmt(i.v))+cell(workbook(i,i.sheet))+'</tr>').join('');
const funds=['public','provincial','federal','municipal','other'];
function funding(r){
 const names=['Provincial','Federal','Municipal','Other public'].filter((v,i)=>r.flags[i+1]===1);
 return names.join(', ')||(r.flags[0]===1?'Public':r.flags[0]===0?'No public flag':'—');
}
const mCaption='Fiscal minus inventory, CAD millions. Estimates can differ in timing or scope, even for the same quarter.';
const mHeader=['Issue','MPI ID','Name','Municipality','Region','Category','Status','Inventory CAD millions','Public','Provincial','Federal','Municipal','Other public','Start','Finish','Excel row','Sheet','Workbook','Linked fiscal IDs','Paired fiscal report','Fiscal CAD millions','Fiscal minus inventory CAD millions','Fiscal source'];
function mCsv(name,rows){
 csv(name,[mHeader,...rows.map(r=>[...r.row,r.issue.sheet,r.issue.url,r.links.map(l=>l.id).join(' | '),
  r.fiscal?.s.q,r.fiscal?.amt[2],r.gap,r.fiscal?r.fiscal.s.url+'#page='+r.fiscal.page:null])]);
}
let mResults=[],mPage=1,mBack='#inventory';
function mRestore(q){
 for(const [key,id] of Object.entries(mFields)){
  const el=$(id);el.value=q.get(key)||'';
  if(el.selectedIndex===-1)el.selectedIndex=0;
 }
 mRender(Number(q.get('page'))||1);
}
const mEntry=r=>'<a href="#mpi-'+r.key+'?issue='+r.issue.q+'">'+esc(r.name)+'</a>';
function mRender(page){
 const params=new URLSearchParams();
 for(const [k,id] of Object.entries(mFields))if($(id).value)params.set(k,$(id).value);
 const {q='',issue,fund,region,category,status,link,sort}=Object.fromEntries(params);
 const terms=tokensOf(q),paired=['paired','different'].includes(link)||sort==='gap';
 const rows=[];
 for(const h of histories.values()){
  if(!hit(h,terms))continue;
  for(let i=h.rows.length-1;i>=0;i--){
   const r=h.rows[i];
   if(issue&&r.issue.q!==issue||region&&region!==r.region||status&&status!==r.status||
      category&&category!==r.category?.replace('Residential Commercial','Residential/Commercial'))continue;
   if(fund&&(fund==='unflagged'?r.flags[0]!==0:r.flags[funds.indexOf(fund)]!==1))continue;
   if(link==='linked'&&!r.links.length||link==='paired'&&r.gap==null||link==='different'&&!r.gap)continue;
   rows.push(r);break;
  }
 }
 const cost=(a,b)=>(a.cost==null)-(b.cost==null)||b.cost-a.cost;
 rows.sort((a,b)=>(sort==='recent'?b.issue.q.localeCompare(a.issue.q)||cost(a,b):
   sort==='name'?0:sort==='gap'?(a.gap==null)-(b.gap==null)||Math.abs(b.gap)-Math.abs(a.gap):cost(a,b))||a.name.localeCompare(b.name));
 mResults=rows;
 const n=rows.length,total=Math.ceil(n/per);
 mPage=Math.max(1,Math.min(total,Math.floor(page)));
 const offset=(mPage-1)*per;
 if(mPage>1)params.set('page',mPage);
 mBack='#inventory'+(params.size?'?'+params:'');
 replace(mBack);
 $('mExport').disabled=!n;
 $('mCount').textContent=n?fmt(offset+1)+'–'+fmt(Math.min(offset+per,n))+' of '+fmt(n):'No matching records';
 cross($('mAcross'),'fiscal',q,alpha.filter(p=>hit(p,terms)).length,'fiscal match');
 if(!terms.length)$('mAcross').textContent='Financial directory →';
 $('mExplain').textContent=([funds.indexOf(fund)>0?'Funding by government level starts in Q2 2018.':'',
   paired?mCaption:'Estimates in CAD millions. A public funding flag can include projects with private funding.']).filter(Boolean).join(' ');
 $('mHead').innerHTML=['Project','Issue',...(paired?['Inventory','Fiscal','Difference']:['Status','Funding','Estimate'])].map(v=>'<th scope="col">'+v+'</th>').join('');
 $('mRows').innerHTML=rows.slice(offset,offset+per).map(r=>'<tr><th scope="row">'+mEntry(r)+'<small>'+esc(r.town||r.region)+(r.links.length?' · Linked to financial reports':'')+'</small></th>'+
  cell(iq(r.issue.q))+(paired?cell(fmt(r.cost))+cell(r.fiscal?proj(r.fiscal.id+'?at='+r.fiscal.s.q,fmt(r.fiscal.amt[2])):'—')+cell(change(r.gap)):
  cell(esc(r.status))+cell(funding(r))+cell(fmt(r.cost)))+'</tr>').join('');
 for(const tr of $('mRows').rows)for(const td of tr.cells)td.dataset.label=$('mHead').cells[td.cellIndex].textContent;
 $('mTable').hidden=!n;
 $('mPages').textContent=n?mPage+' / '+total:'';
 $('mPrev').disabled=mPage===1;$('mNext').disabled=mPage>=total;
}
$('mExport').onclick=()=>mCsv('BC-inventory',mResults);
$('mReset').onclick=()=>{mRestore(new URLSearchParams());$('mQuery').focus()};
for(const id of ['mPrev','mNext'])$(id).onclick=()=>{
 mRender(mPage+(id==='mPrev'?-1:1));$('mCount').scrollIntoView({block:'start'});
};
function mDetail(h,q){
 const rows=h.rows,sel=rows.find(r=>r.issue.q===q.get('issue'))||rows.at(-1);
 const paired=rows.some(r=>r.fiscal);
 $('mTitle').textContent=sel.name;
 $('mBack').href=mBack;
 $('mMeta').textContent=['MPI '+sel.key,sel.town,sel.region,sel.category,iq(sel.issue.q)].filter(Boolean).join(' · ');
 $('mEstimate').textContent='Inventory estimate '+(sel.cost==null?'—':'$'+fmt(sel.cost)+' million')+
   (sel.gap!=null?' · Fiscal estimate $'+fmt(sel.fiscal.amt[2])+' million':'')+' · '+sel.status;
 $('mSave').onclick=()=>mCsv('BC-MPI-'+sel.key,rows);
 $('mReferences').innerHTML=sel.links.length?'<h2>Financial reports</h2>'+sel.links.map(l=>
   '<p>'+proj(l.id+(sel.fiscal?.id===l.id?'?at='+sel.fiscal.s.q:''),l.label)+' '+esc(l.note||'')+'</p>').join(''):
   '<p>No financial report linked. <a href="#fiscal?q='+encodeURIComponent(sel.name)+'">Search the directory</a></p>';
 $('mFoot').textContent=paired?mCaption:'Estimated project costs in CAD millions.';
 $('mHistoryHead').innerHTML='<tr>'+['Issue','Status','Start','Finish','Funding','Inventory',...(paired?['Fiscal','Difference']:[]),'Source'].map(v=>'<th scope="col">'+v+'</th>').join('')+'</tr>';
 $('mHistory').innerHTML=rows.slice().reverse().map(r=>'<tr'+(r===sel?' class="selected"':'')+'><th scope="row"><a href="#inventory?issue='+r.issue.q+'">'+iq(r.issue.q)+'</a>'+
  (r.name!==sel.name?'<small>'+esc(r.name)+'</small>':'')+'</th>'+cell(esc(r.status))+cell(esc(r.start||'—'))+cell(esc(r.finish||'—'))+cell(funding(r))+cell(fmt(r.cost))+
  (paired?cell(r.fiscal?proj(r.fiscal.id+'?at='+r.fiscal.s.q,fmt(r.fiscal.amt[2])):'—')+cell(change(r.gap)):'')+cell(workbook(r.issue,'Row '+r.num))+'</tr>').join('');
 for(const tr of $('mHistory').rows)for(const td of tr.cells)td.dataset.label=$('mHistoryHead').rows[0].cells[td.cellIndex].textContent;
}
function fiscalReference(r){
 const links=fiscalLinks.get(r.id)||[];
 $('crossRef').hidden=!links.length;
 $('crossRef').innerHTML=links.length?'<h2>Major Projects Inventory</h2>'+links.map(l=>{
  const rows=histories.get(l.key).rows;
  const match=rows.find(t=>t.issue.cut===r.s.cut);
  const t=match||rows.at(-1);
  return '<p>'+mEntry(t)+' · MPI '+l.key+'</p><p class="minor">'+esc(l.note||
    (match?'Inventory '+fmt(t.cost)+' · Fiscal '+fmt(r.amt[2])+' · '+iq(t.issue.q)+' · CAD millions. Timing and scope can differ.':
     'No inventory observation for this quarter. Last listed in '+iq(t.issue.q)+'.'))+'</p>';
 }).join(''):'';
}
// Merge only the reviewed one-to-one matches. Related work remains searchable separately.
const directory=[],joined=new Set();
function addEntry(p,h){
 const f=p?.rows.at(-1),m=h?.rows.at(-1);
 const useFiscal=f&&(!m||f.s.cut>=m.issue.cut);
 directory.push({p,h,f,m,name:p?.name||m.name,place:m?.town||f?.group||'—',
  date:useFiscal?f.s.cut:m.issue.cut,cost:useFiscal?f.amt[2]:m.cost,
  source:useFiscal?'Financial report':'Inventory',
  terms:[...new Set([...(p?.tokens||[]),...(h?.tokens||[]),norm(m?.region||''),norm(m?.category||''),norm(f?.group||'')])],
  count:(p?.rows.length||0)+(h?.rows.length||0)});
}
for(const p of alpha){
 const direct=fiscalLinks.get(p.id)?.find(l=>l.type==='project');
 if(direct)joined.add(direct.key);
 addEntry(p,direct&&histories.get(direct.key));
}
for(const [key,h] of histories)if(!joined.has(key))addEntry(null,h);
let dirBack='#projects',dirPage=1,dirRows=[],fromDirectory=false;
function browse(n=1){
 const q=$('dSearch').value,terms=tokensOf(q),source=$('dSource').value,sort=$('dSort').value;
 dirRows=directory.filter(r=>(!source||({both:r.p&&r.h,fiscal:r.p,inventory:r.h,public:r.p||r.h.rows.some(v=>v.flags[0]===1)})[source])&&
  terms.every(t=>r.terms.some(s=>s.includes(t))));
 dirRows.sort((a,b)=>(sort==='name'?0:sort==='recent'?b.date.localeCompare(a.date):
  (a.cost==null)-(b.cost==null)||b.cost-a.cost)||a.name.localeCompare(b.name,'en-CA'));
 const total=dirRows.length,pages=Math.ceil(total/per);
 dirPage=Math.max(1,Math.min(pages,Math.floor(n)||1));
 const offset=(dirPage-1)*per,params=new URLSearchParams();
 for(const [k,v] of Object.entries({q,source,sort,page:dirPage>1?dirPage:''}))if(v)params.set(k,v);
 dirBack='#projects'+(params.size?'?'+params:'');
 if(location.hash||params.size)replace(dirBack);
 $('dCount').textContent=total?fmt(offset+1)+'–'+fmt(Math.min(offset+per,total))+' of '+fmt(total)+' entries':'No matching entries';
 $('dPrev').disabled=dirPage===1;$('dNext').disabled=dirPage>=pages;$('dCsv').disabled=!total;
 $('dPage').textContent=total?dirPage+' / '+pages:'';
 $('dRows').innerHTML=dirRows.slice(offset,offset+per).map(r=>{
  const {p,m}=r,mpi=m?'mpi-'+m.key:'';
  const links=[p?proj(p.id,'Financial reports'):'',m?proj(mpi,'Inventory'):''].filter(Boolean).join(' · ');
  return '<tr><th scope="row">'+proj(p?.id||mpi,r.name)+'<small>'+links+'</small></th>'+
    cell(esc(r.place))+cell(r.date)+cell(fmt(r.count))+cell(fmt(r.cost))+'</tr>';
 }).join('');
 for(const tr of $('dRows').rows)for(const td of tr.cells)td.dataset.label=$('dHead').cells[td.cellIndex].textContent;
}
function dirRestore(q){
 for(const [name,id] of [['q','dSearch'],['source','dSource'],['sort','dSort']]){
  $(id).value=q.get(name)||'';if($(id).selectedIndex===-1)$(id).selectedIndex=0;
 }
 browse(+q.get('page'));
}
$('dSearch').oninput=$('dSource').onchange=$('dSort').onchange=()=>browse();
$('dReset').onclick=()=>{dirRestore(new URLSearchParams());$('dSearch').focus()};
for(const id of ['dNext','dPrev'])$(id).onclick=()=>{browse(dirPage+(id==='dNext'?1:-1));$('dCount').scrollIntoView()};
$('dCsv').onclick=()=>csv('BC-project-directory',[['Project','Location or sector','Through','Estimate CAD millions','Estimate source','Records','Financial ID','Inventory ID','Financial estimate CAD millions','Financial cutoff','Inventory estimate CAD millions','Inventory issue'],
 ...dirRows.map(r=>[r.name,r.place,r.date,r.cost,r.source,r.count,r.p?.id,r.m?.key,r.f?.amt[2],r.f?.s.cut,r.m?.cost,r.m?.issue.q])]);

const reg=sources.slice().reverse().map(s=>'<tr><th scope="row">'+pdf(s,s.pages.split(/[-–]/)[0],s.title)+'</th>'+cell(s.date)+cell(s.cut)+cell(fmt(s.totals[2]))+cell('<a href="#fiscal?report='+s.q+'" aria-label="'+s.byId.size+' entries in '+esc(s.title)+'">'+s.byId.size+' →</a>')+'</tr>');
$('register').innerHTML=reg.join('');
const panes=[...document.querySelectorAll('[data-pane]')],nav=[...document.querySelectorAll('nav a')];
let previous='',position=0;
function record(p,q){
 pick.value=p.id;
 $('metadata').textContent=p.rows.length+(p.rows.length===1?' report':' reports')+' · '+p.rows[0].s.label+(p.rows.length===1?'':' – '+p.rows.at(-1).s.label);
 $('allrows').open=false;
 restoring=true;show();
 const n=p.rows.findIndex(r=>r.s.q===q.get('at'));
 if(n!==-1){at.value=n;draw()}
 restoring=false;$('back').href=back;
 position=results.findIndex(v=>v.p.id===p.id);
 $('pos').textContent=position<0?'':(position+1)+' of '+results.length;
 $('older').hidden=position<=0;$('newer').hidden=position<0||position>=results.length-1;
}
for(const id of ['older','newer'])$(id).onclick=()=>{
 const r=results[position+(id==='older'?-1:1)];if(r)location.hash=r.p.id+(edition.value?'?at='+edition.value:'');
};
function route(initial=false){
 const [key,args]=location.hash.slice(1).split('?'),q=new URLSearchParams(args);
 const p=projects.get(key);
 const h=/^mpi-[0-9]+$/.test(key)?histories.get(+key.slice(4)):null;
 const targets={counting:'data',overlap:'analysis',scope:'data',issues:'data',hospital:'analysis',review:'analysis',annual:'analysis',sensitivity:'analysis',study:'analysis',pair:'compare'};
 const sub=Object.hasOwn(targets,key);
 const oldFilter=key==='projects'&&['report','sector','cost','change'].some(k=>q.has(k));
 const view=oldFilter?'fiscal':h?'inventoryRecord':p?'detail':sub?targets[key]:['detail','inventoryRecord'].includes(key)?'fiscal':panes.some(x=>x.dataset.pane===key)?key:'projects';
 const prior=activePane;
 activePane=view;
 if(view==='projects')dirRestore(q);
 if(view==='fiscal')restore(q);
 else if(initial)restore(new URLSearchParams());
 if(view==='inventory')mRestore(q);
 if(h)mDetail(h,q);
 if(view==='compare'){
  start.value=report.get(q.get('from'))?.i??40;if(!start.value)start.value=40;
  end.value=report.get(q.get('to'))?.i??42;
  measure.value=/^[0-6]$/.test(q.get('by'))?q.get('by'):2;
  pair();
 }
 if(p)record(p,q);
 if(p||h){
  if(prior!=='detail'&&prior!=='inventoryRecord')fromDirectory=prior==='projects';
  const link=$(p?'back':'mBack');
  if(fromDirectory)link.href=dirBack;
  link.textContent='← '+(fromDirectory?'Project directory':p?'Financial reports':'Major Projects Inventory');
  if(p&&fromDirectory){$('older').hidden=$('newer').hidden=true;$('pos').textContent=''}
 }
 const current=panes.find(x=>x.dataset.pane===view);
 panes.forEach(s=>s.hidden=s!==current);
 nav.forEach(a=>a.hash==='#'+(h?'inventory':p?'fiscal':view)?a.setAttribute('aria-current','page'):a.removeAttribute('aria-current'));
 document.title=(p?p.name:current.querySelector('h1').textContent)+' · B.C. Capital Ledger';
 if(sub&&$(key)){
  if($(key).tagName==='DETAILS')$(key).open=true;
  $(key).scrollIntoView();
 }else if(view==='fiscal'&&prior==='detail'&&previous===back&&lastVisited&&$('records').querySelector('a[href="'+lastVisited+'"]')){
  window.scrollTo(0,scrollYBefore);
  $('records').querySelector('a[href="'+lastVisited+'"]').focus({preventScroll:true});
 }else{
  window.scrollTo(0,0);
  if(!initial)$('main').focus({preventScroll:true});
 }
}
$('records').onclick=e=>{
 const a=e.target.closest('a');
 if(a){scrollYBefore=window.scrollY;previous=back;lastVisited=a.hash}
};
document.addEventListener('click',e=>{
 const a=e.target.closest('a');if(a?.getAttribute('href')==='#main'){e.preventDefault();$('main').focus();$('main').scrollIntoView();return}if(!a||e.defaultPrevented||!a.getAttribute('href')?.startsWith('#'))return;
 if(a.hash===location.hash&&a.hash!=='#main'){e.preventDefault();route()}
});
window.addEventListener('hashchange',()=>{if(location.hash!=='#main')route()});
if('scrollRestoration' in history)history.scrollRestoration='manual';
start.value=40;end.value=42;measure.value=2;
opening(0);bounds();pair();watch();route(true);
window.addEventListener('pageshow',e=>{
 if(!e.persisted){pair();watch();bounds();bridge()}
});
})();
