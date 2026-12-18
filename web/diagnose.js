import {$,busy,message,request,table} from './ui.js';
import {fmt,value} from './draw.js';

export function attachDiagnosis(run){
  const {spec:d,readings}=run;
  const labels={output:'Output (V)',current:d.kind==='amplifier'?'Feedback current (mA)':'Branch current (mA)',
    phase:'Phase (°)',upper:'Output at '+value(10*d.target,'Hz')+' (V)'};
  const keys=Object.keys(readings);
  const form=$('diagnostics');
  $('faultHelp').textContent=(run.ac?'Use peak amplitudes at '+value(d.target,'Hz')+' unless otherwise labelled. ':'')+
    'Placeholders show the nominal readings. Start with one observation.';
  $('ranking').hidden=true;
  $('observations').replaceChildren(...keys.map(k=>{
    const label=document.createElement('label');
    label.textContent=labels[k];
    const input=document.createElement('input');
    input.type='number';
    input.step='any';
    input.min=k==='phase'?-180:0;
    if(k==='phase')input.max=180;
    input.name=k;
    input.placeholder=fmt(readings[k],5);
    label.append(input);
    return label;
  }));
  form.onreset=()=>{$('ranking').hidden=true;message('error','')};
  form.oninput=()=>{$('ranking').hidden=true};
  const fetchRanking=observations=>request('diagnose',{design:d,observations});
  async function diagnose(){
    const observations=keys.filter(k=>form.elements[k].value!=='')
      .map(k=>({metric:k,value:+form.elements[k].value}));
    if(!observations.length)throw Error('Enter at least one measured value.');
    const result=await fetchRanking(observations);
    if(!form.elements.output.isConnected||run.spec!==currentSpec)return;
    const {ranked,next,outside,ambiguous}=result;
    $('finding').textContent=outside?'No close match':ambiguous?'Several faults fit':'Best fit · '+ranked[0].label;
    $('next').textContent=outside?'Recheck the circuit, input amplitude and units. None of the tested single-part changes fits well.':
      next?'Measure next — '+labels[next]+'. Compare the predicted values below.':
      ambiguous?'These readings cannot separate the remaining candidates. Try measuring the parts independently.':
      'The leading candidate fits the readings. Confirm the component value independently.';
    const cols=next?[next,...keys.filter(k=>k!==next)]:keys;
    $('hypotheses').replaceChildren(table(['Candidate','Weight',...cols.map(k=>labels[k])],
      ranked.slice(0,5).map(h=>[h.label,outside?'—':(h.weight*100).toFixed(1)+'%',...cols.map(k=>fmt(h.predicted[k],5))])));
    $('ranking').hidden=false;
  }
  currentSpec=d;
  form.onsubmit=e=>{e.preventDefault();busy(form.querySelector('button'),diagnose)};
  $('demo').onclick=()=>busy($('demo'),async()=>{
    const r=await fetchRanking([{metric:'output',value:readings.output}]);
    if(d!==currentSpec)return;
    const simulated=r.ranked.find(h=>h.label==='R1 × 2').predicted;
    form.reset();
    form.elements.output.value=fmt(simulated.output,7);
    await diagnose();
  });
}
let currentSpec;
