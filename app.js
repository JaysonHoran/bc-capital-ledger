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
 const colour=dark?'#ffd087':'#0c6456',ink=dark?'#d6e8e3':'#425f66';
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
 const end=[40,42,43][index],sum=cum[end],s=sources[end];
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
const pick=$('pick'),find=$('find'),sector=$('sector'),at=$('at');
opt(sector,'All sectors','');
for(const v of [...new Set(ledger.observations.map(r=>r[4]))].sort())opt(sector,v,v);
const examples=[['Fraser River Tunnel','bc-4ccd7c8dc2'],['Site C','bc-4f98c47fd1'],['Royal Columbian','bc-f5791d8c83'],['Surrey Langley SkyTrain','bc-f399973ade'],['Broadway Subway','bc-5183eabe82']];
$('quick').innerHTML=examples.map(([l,id])=>proj(id,l)).join('');
const clean=x=>x.toLowerCase().normalize('NFKD').replace(/[\u0300-\u036f]/g,'').replace(/[^\p{L}\p{N}]/gu,'');
for(const p of alpha)p.tokens=[...new Set(p.rows.map(r=>clean(r.raw)))];
function filter(selected){
 const tokens=find.value.trim().split(/\s+/).map(clean);
 const group=alpha.filter(p=>(!sector.value||p.rows.some(r=>r.sector===sector.value))&&tokens.every(t=>p.tokens.some(x=>x.includes(t))));
 pick.replaceChildren();
 for(const p of group)opt(pick,p.name,p.id);
 $('count').textContent='('+group.length+')';pick.disabled=group.length===0;
 $('sheet').hidden=!group.length;$('empty').hidden=!!group.length;
 if(!group.length)return;
 if(group.some(p=>p.id===selected))pick.value=selected;
 show();
}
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
find.oninput=sector.onchange=()=>filter(pick.value);
pick.onchange=show;
function focus(id,scroll){
 find.value='';sector.value='';filter(id);
 if(scroll)$('projects').scrollIntoView();
}
$('clear').onclick=()=>focus(examples[0][1],false);
function go(){
 const id=location.hash.slice(1);
 if(projects.has(id))focus(id,true);
}
window.addEventListener('hashchange',go);
document.addEventListener('click',e=>{
 const a=e.target.closest('a');
 if(a&&a.hash===location.hash&&projects.has(a.hash.slice(1))){e.preventDefault();go()}
});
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
start.onchange=end.onchange=measure.onchange=pair;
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
$('register').innerHTML=sources.map(s=>'<tr><th scope="row">'+pdf(s,s.pages.split(/[-–]/)[0],s.title)+'</th>'+cell(s.date)+cell(s.cut)+cell(fmt(s.totals[2]))+'</tr>').join('');
start.value=40;end.value=42;measure.value=2;
opening(0);bounds();focus(examples[0][1],false);pair();watch();go();
window.addEventListener('pageshow',e=>{
 if(e.persisted)return;
 if(!projects.has(location.hash.slice(1)))filter(pick.value);
 pair();watch();bounds();bridge();
});
})();
