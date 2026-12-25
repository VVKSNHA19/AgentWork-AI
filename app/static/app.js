const $ = id => document.getElementById(id);
const make = (tag, text, cls) => {const el=document.createElement(tag); if(text!==undefined)el.textContent=text;if(cls)el.className=cls;return el;};
const api = async (path, options={}) => {
  const response=await fetch('/api'+path,{...options,headers:{'Content-Type':'application/json','X-API-Key':$('key').value,...options.headers}});
  const data=await response.json();
  if(!response.ok) throw new Error(typeof data.detail==='string'?data.detail:'Request failed ('+response.status+')');
  return data;
};
const money = n => new Intl.NumberFormat('en-IN',{style:'currency',currency:'INR',maximumFractionDigits:0}).format(n);
function show(run){
  $('answer').textContent=run.answer; $('answer').className='';
  $('runstatus').textContent=run.status.replaceAll('_',' ');$('runstatus').className='pill '+(run.status==='awaiting_approval'?'pending':'');
  $('latency').textContent=run.latency_ms+' ms';$('generator').textContent=run.generator;
  $('steps').replaceChildren(...run.trace.map(s=>make('li',s)));
  $('warnings').replaceChildren(...run.warnings.map(w=>make('div',w,'warning')));
  $('sourceCount').textContent=run.evidence.length+' sources';
  $('sources').replaceChildren();
  if(!run.evidence.length)$('sources').append(make('div','No document evidence for this workflow.','placeholder'));
  run.evidence.forEach(h=>{const item=make('div',undefined,'source');item.append(make('strong',h.source+' · BM25 '+h.score),make('div',h.passage));$('sources').append(item)});
  $('chart').replaceChildren();
  const max=Math.max(1,...run.rows.map(r=>r.revenue_inr));
  run.rows.forEach(r=>{const row=make('div',undefined,'barrow'), label=make('div',undefined,'barlabel'),track=make('div',undefined,'track'),bar=make('div',undefined,'bar');label.append(make('span',r.label+' · '+r.orders+' orders'),make('strong',money(r.revenue_inr)));bar.style.width=(r.revenue_inr/max*100)+'%';track.append(bar);row.append(label,track);$('chart').append(row)});
  $('approval').replaceChildren();
  if(run.status==='awaiting_approval'){
    $('approval').append(make('div','Review only: no email will be sent.','warning'));
    ['approved','rejected'].forEach(d=>{const b=make('button',d==='approved'?'Approve draft':'Reject draft','decision '+(d==='rejected'?'reject':''));b.onclick=async()=>{try{show(await api('/runs/'+run.id+'/decision',{method:'POST',body:JSON.stringify({decision:d})}));await history()}catch(e){$('approval').append(make('div',e.message,'warning'))}};$('approval').append(b)});
  }
}
async function history(){
  try{
    const runs=await api('/runs');$('historyList').replaceChildren();
    if(!runs.length)$('historyList').append(make('div','No runs yet.','placeholder'));
    runs.forEach(r=>{const b=make('button',undefined,'history-row');b.append(make('span',r.question.slice(0,100)),make('small',r.route+' · '+r.status));b.onclick=()=>{show(r);$('runstatus').scrollIntoView({behavior:'smooth'})};$('historyList').append(b)});
  }catch(e){$('historyList').textContent=e.message}
}
$('submit').onclick=async()=>{
  const q=$('question').value.trim();if(q.length<3){$('question').focus();return}
  $('submit').disabled=true;$('runstatus').textContent='Running…';$('runstatus').className='pill neutral';$('answer').textContent='Executing workflow…';['warnings','chart','approval'].forEach(id=>$(id).replaceChildren());
  $('steps').replaceChildren(make('li','Running…'));$('sources').textContent='Waiting for evidence…';$('sourceCount').textContent='—';$('latency').textContent='—';$('generator').textContent='—';
  try{show(await api('/runs',{method:'POST',body:JSON.stringify({question:q,route:$('route').value})}));await history()}
  catch(e){$('runstatus').textContent='Failed';$('answer').textContent=e.message;$('sources').textContent='No result.';$('steps').textContent='Workflow failed.'}
  finally{$('submit').disabled=false}
};
document.querySelectorAll('[data-q]').forEach(b=>b.onclick=()=>{$('question').value=b.dataset.q;$('route').value='auto';$('question').focus()});
$('newTask').onclick=()=>{$('question').value='';$('composer').scrollIntoView({behavior:'smooth'});$('question').focus()};
$('viewHistory').onclick=()=>{$('history').scrollIntoView({behavior:'smooth'});history()};
$('refresh').onclick=history;$('key').onchange=history;
api('/health').then(h=>$('health').textContent=h.transport+' · '+h.generator).catch(()=>$('health').textContent='Server unavailable');
history();
