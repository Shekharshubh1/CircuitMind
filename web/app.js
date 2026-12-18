import {$,request,busy,dialog,message,table,exportsFor} from './ui.js';
import {fmt,part,value,schematic,plot} from './draw.js';
import {attachDiagnosis} from './diagnose.js';

const types={
  lowpass:['Cutoff frequency','Hz',1000,['R1','C1']],
  highpass:['Cutoff frequency','Hz',120,['C1','R1']],
  bandpass:['Centre frequency','Hz',440,['R1','L1','C1']],
  divider:['Output voltage','V',3.3,['R1','R2']],
  amplifier:['Voltage gain','V/V',11,['R1','R2']]
};
const units={R:['Ω',1],C:['nF',1e-9],L:['mH',1e-3]};
let run, count=0, mode='magnitude', finding=false;

function setKind(parts={}){
  const [label,unit,target,keys]=types[$('kind').value];
  $('targetLabel').textContent=label;
  $('targetUnit').textContent=unit;
  $('target').value=target;
  $('target').min=unit==='V'?.001:1;
  $('target').max=unit==='Hz'?1e6:unit==='V'?24:100;
  $('pins').open=Object.keys(parts).length>0;
  $('locks').innerHTML=keys.map(k=>{
    const [u,m]=units[k[0]];
    return `<label>${k}<span class="unit"><input id="lock${k}" type="number" step="any" min="0" placeholder="Auto" value="${parts[k]?fmt(parts[k]/m,12):''}"><b>${u}</b></span></label>`;
  }).join('');
}
function spec(){
  const kind=$('kind').value, parts={};
  for(const k of types[kind][3]){
    const v=$('lock'+k).value;
    if(v!=='')parts[k]=Number(fmt(+v*units[k[0]][1],12));
  }
  return {kind,target:+$('target').value,vin:+$('vin').value,tolerance:+$('tol').value,series:$('series').value,parts};
}
function load(d){
  $('kind').value=d.kind;
  setKind(d.parts);
  $('target').value=d.target;
  $('vin').value=d.vin;
  $('dirty').hidden=false;
}
function tab(fault){
  finding=fault;
  for(const [id,selected] of [['work',!fault],['fault',fault]]){
    $(id).classList.toggle('active',selected);
    $(id).setAttribute('aria-pressed',selected);
  }
  $('finder').hidden=!fault||!run;
  $('bench').hidden=fault||!run;
  if(run)draw();
  if(fault&&window.innerWidth<761)$('title').scrollIntoView();
}
function draw(){
  if(!run||finding)return;
  for(const id of ['magnitude','phase','wave'])$(id).classList.toggle('selected',id===mode);
  $('plotModes').hidden=!run.ac;
  $('plotTitle').textContent=run.ac?(mode==='wave'?'Steady-state waveform':'Frequency response'):'DC transfer curve';
  plot(run,mode,$('chart'),$('legend'),$('readout'));
}
function switchSchematic(deck){
  $('drawing').hidden=deck;
  $('expand').hidden=deck;
  $('deck').hidden=!deck;
  $('netlist').classList.toggle('selected',deck);
  $('diagram').classList.toggle('selected',!deck);
}
function render(result){
  run=result;
  const {spec:d,readings:y,actual,error,unit,met,spice}=run;
  $('title').textContent=$('kind').querySelector(`option[value="${d.kind}"]`).textContent;
  $('runName').textContent=`RUN ${String(++count).padStart(2,'0')}   /   ${run.ac?'AC SWEEP':'DC SWEEP'}`;
  const states={verified:'ngspice verified',unavailable:'Analytical only',mismatch:'SPICE mismatch',failed:'SPICE check failed'};
  $('verified').className='badge '+(spice.status==='verified'?'':spice.status==='unavailable'?'plain':'warn');
  message('verified',states[spice.status]);
  $('verified').title=spice.points?`${spice.points} points · max deviation ${fmt(spice.max_error_v)} V`:'Install ngspice or check the executable.';
  $('drawing').innerHTML=schematic(run);
  $('reference').innerHTML=$('drawing').innerHTML;
  $('deck').textContent=run.deck;
  $('met').textContent=met?'Within limit':'Outside limit';
  $('met').className='badge'+(met?'':' warn');
  const actualValue=run.ac?value(actual,'Hz',5):fmt(actual,5)+' '+unit;
  const [amount,u]=actualValue.split(' ');
  $('metric').innerHTML=`<span>${types[d.kind][0]}</span><strong>${amount} <em>${u}</em></strong>`;
  const metrics=[
    ['Target',run.ac?value(d.target,'Hz',6):fmt(d.target,6)+' '+unit],['Error',fmt(error,3)+' %'],
    [run.ac?'Output at target':'Output',value(y.output,'V')],
    run.ac?['Phase at target',fmt(y.phase,4)+'°']:[d.kind==='divider'?'Current':'Feedback current',value(y.current/1000,'A')]
  ];
  $('metrics').innerHTML=metrics.map(([l,v])=>`<div class="datum"><span>${l}</span><b>${v}</b></div>`).join('');
  $('traceTitle').textContent=`Optimization history · ${run.evaluated.toLocaleString('en-US')} ${run.evaluated===1?'candidate':'candidates'}`;
  const keys=Object.keys(run.parts);
  $('trace').replaceChildren(table(['Trial',...keys,'Result ('+unit+')','Error'],
    run.trace.map(t=>[t.index,...keys.map(k=>part(k,t.parts[k])),fmt(t.actual,6),fmt(t.error,4)+'%'])));
  const caption=document.createElement('p');
  caption.className='note';
  caption.textContent='Up to five improving candidates are shown. The final row is the selected design.';
  $('trace').append(caption);
  message('explanation','');
  $('export').disabled=false;
  $('dirty').hidden=JSON.stringify(spec())===JSON.stringify(d);
  if(!run.ac)mode='magnitude';
  switchSchematic(false);
  attachDiagnosis(run);
  tab(finding);
}
async function simulate(){
  await busy($('simulate'),async()=>{
    const d=spec();
    const result=await request('simulate',d);
    render(result);
    if(window.innerWidth<761&&count>1)$('title').scrollIntoView({block:'start'});
  });
}
$('design').onsubmit=e=>{e.preventDefault();simulate()};
$('design').oninput=()=>{$('dirty').hidden=false};
$('kind').onchange=()=>setKind();
$('reset').onclick=()=>{
  $('design').reset();
  $('brief').value=$('brief').defaultValue;
  $('photo').value='';
  message('photoInfo','');
  message('hint','');
  setKind();
  $('dirty').hidden=false;
};
$('fault').onclick=()=>tab(true);
$('work').onclick=()=>tab(false);
$('diagram').onclick=()=>switchSchematic(false);
$('netlist').onclick=()=>switchSchematic(true);
$('expand').onclick=()=>dialog('Circuit schematic','<div class="board">'+schematic(run)+'</div>');
$('export').onclick=()=>exportsFor(run);
$('explain').onclick=()=>busy($('explain'),async()=>{
  const current=run;
  const note=await request('explain',current.spec);
  if(current===run)message('explanation',note.text+(note.mode==='Offline rules'?'':' · Model output, verify against the sweep.'));
});
$('attach').onclick=()=>$('photo').click();
$('photo').onchange=()=>message('photoInfo',$('photo').files[0]?.name||'');
$('parse').onclick=()=>busy($('parse'),async()=>{
  const body={text:$('brief').value};
  const file=$('photo').files[0];
  if(file){
    if(file.size>2e6)throw Error('Select an image below 2 MB.');
    body.image=await new Promise((resolve,reject)=>{
      const r=new FileReader();
      r.onload=()=>resolve(r.result);
      r.onerror=()=>reject(Error('Image could not be read.'));
      r.readAsDataURL(file);
    });
  }
  const d=await request('interpret',body);
  load(d);
  message('hint','Review topology, values and fixed parts, then run the simulation.');
});
for(const id of ['magnitude','phase','wave'])$(id).onclick=()=>{mode=id;draw()};
new ResizeObserver(()=>draw()).observe($('chart'));
setKind();
request('config').then(c=>{
  $('mode').textContent=c.mode;
  $('attach').hidden=!c.vision;
  $('engine').textContent=c.spice?'Analytical solver + ngspice':'Analytical solver';
  if(c.mode==='Model API')message('hint','Your configured model may receive this brief and any attached image.');
}).catch(e=>message('error',e.message));
simulate();
