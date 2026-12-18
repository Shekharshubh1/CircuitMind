export const $=id=>document.getElementById(id);
const icons={
  mic:'M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0zM5 10v1a7 7 0 0 0 14 0v-1M12 18v4M9 22h6',
  pulse:'M2 12h5l3-9 4 18 3-9h5',
  probe:'M16 3l5 5-9 9H7v-5zM7 17l-5 5M13 6l5 5',
  book:'M3 4q5-2 9 1 4-3 9-1v16q-5-2-9 1-4-3-9-1zM12 5v16',
  download:'M12 3v12m-5-5 5 5 5-5M4 15v5h16v-5',
  spark:'M10 3q0 8 8 9-8 1-8 9-1-8-8-9 7-1 8-9M19 2v6m-3-3h6',
  clip:'M21 10 12 19a6 6 0 0 1-9-8l8-8a4 4 0 0 1 6 6l-8 8a2 2 0 0 1-3-3l8-8',
  right:'M4 12h16m-6-6 6 6-6 6',
  reset:'M3 4v6h6M3 10a9 9 0 1 1 1 7',
  play:'M6 4v16l14-8z',
  expand:'M9 4H4v5M15 4h5v5M9 20H4v-5M15 20h5v-5',
  close:'M6 6l12 12M6 18 18 6'
};
document.querySelectorAll('[data-icon]').forEach(el=>{
  el.outerHTML=`<svg viewBox="0 0 24 24" aria-hidden="true"><path d="${icons[el.dataset.icon]}"/></svg>`;
});
export function message(id,text){
  $(id).textContent=text;
  $(id).hidden=!text;
}
export async function request(path,body){
  const r=await fetch('/api/'+path,body?{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)}:{});
  const data=await r.json();
  if(!r.ok)throw new Error(data.detail||'The request failed.');
  return data;
}
export async function busy(button,task){
  message('error','');
  button.disabled=true;
  const saved=button.innerHTML;
  button.textContent='Working…';
  try{await task()}catch(e){
    message('error',e.message);
    $('error').scrollIntoView({block:'nearest'});
  }finally{
    button.innerHTML=saved;
    button.disabled=false;
  }
}
export function table(headers,rows){
  const container=document.createElement('table');
  [headers,...rows].forEach((cells,i)=>{
    const tr=container.insertRow();
    cells.forEach(v=>{
      const td=document.createElement(i?'td':'th');
      td.textContent=v;
      tr.append(td);
    });
  });
  return container;
}
export function dialog(title,content){
  $('modalTitle').textContent=title;
  if(typeof content==='string')$('content').innerHTML=content;
  else $('content').replaceChildren(content);
  $('modal').showModal();
}
$('close').onclick=()=>$('modal').close();
$('help').onclick=()=>dialog('Using CircuitMind',`
  <p><strong>Design</strong><br>Describe a circuit, fill the fields and review the values. Try “5 V to 3.3 V divider” or “high-pass filter at 120 Hz”. A configured model can interpret less structured requests.</p>
  <p><strong>Simulate</strong><br>Set a target and fix any parts you already have. The solver searches the selected series. Error is the nominal deviation from the target. Component tolerances and parasitics are excluded.</p>
  <p><strong>Inspect</strong><br>Hover over the plot or use the arrow keys. Filter waveforms show steady-state sine waves at the target frequency. The SPICE deck uses a 1 V AC reference for transfer gain.</p>
  <p><strong>Diagnose</strong><br>Load a sample fault or enter your readings. Current refers to the series branch or amplifier feedback branch. Compare the recommended reading with each candidate.</p>
  <p><strong>Scope</strong><br>These are ideal educational models. Check all AI suggestions and real-world component limits independently.</p>`);
function download(name,body,type){
  const link=document.createElement('a');
  link.href=URL.createObjectURL(new Blob([body],{type}));
  link.download='CircuitMind-'+name;
  link.click();
  setTimeout(()=>URL.revokeObjectURL(link.href),3000);
}
export function exportsFor(run){
  const list=document.createElement('div');
  const data=[
    ['SPICE netlist (.cir)','circuit.cir',run.deck,'text/plain'],
    ['Design and results (.json)','report.json',JSON.stringify(run,null,2),'application/json'],
    ['Sweep data (.csv)','sweep.csv',(run.ac?'frequency_Hz,gain_dB,phase_deg':'input_V,output_V')+'\n'+
      run.plot.map(row=>row.slice(0,run.ac?3:2).join(',')).join('\n')+'\n','text/csv'],
    ['Circuit schematic (.svg)','schematic.svg',$('drawing').innerHTML.replace('<svg ',
      '<svg xmlns="http://www.w3.org/2000/svg" ').replace(/(<svg[^>]*>)/,
      '$1<style>text{font:600 15px monospace;fill:#243151}.part,.signal{fill:#6044de}</style>'),'image/svg+xml']
  ];
  for(const [text,name,body,type] of data){
    const button=document.createElement('button');
    button.className='outline';
    button.textContent=text;
    button.onclick=()=>{download(name,body,type);$('modal').close()};
    list.append(button);
  }
  const edit=document.createElement('button');
  edit.className='outline';
  edit.textContent='Editable KiCad schematic (.kicad_sch)';
  edit.onclick=()=>busy(edit,async()=>{
    const result=await request('kicad',run.spec);
    download('circuit.kicad_sch',result.source,'text/plain');
    $('modal').close();
  });
  list.append(edit);
  dialog('Export this run',list);
}
