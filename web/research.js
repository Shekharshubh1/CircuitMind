import {$,message,request,busy} from './ui.js';

let latest, revision=0;
const examples={
  lowpass:'What happens if I double C1?',
  highpass:'Why does the capacitor block DC?',
  bandpass:'What changes the bandwidth?',
  divider:'How does a load affect R2?',
  amplifier:'Why might a real amplifier clip?'
};

function invalidate(){
  revision++;
  $('answerPanel').hidden=true;
  $('explanation').textContent='';
  $('sources').replaceChildren();
}

export function configureResearch(config){
  $('retriever').textContent=config.retrieval;
  if(config.mode==='Model API'){
    message('privacy','Your question and up to three matching excerpts can be sent to the configured model provider. Only attach material you may share.');
  }
}

export function resetResearch(run){
  latest=run;
  invalidate();
  $('question').value='';
  $('question').placeholder=examples[run.spec.kind];
}

function selection(){
  const file=$('paper').files[0];
  $('paperName').textContent=file?file.name:'PDF, TXT or MD · up to 2 MB';
  $('clearPaper').hidden=!file;
  invalidate();
}
$('clearPaper').onclick=()=>{$('paper').value='';selection()};
$('addPaper').onclick=()=>$('paper').click();
$('paper').onchange=selection;
$('question').oninput=invalidate;

function readFile(file){
  if(file.size>2000000)throw Error('Reference files must be 2 MB or smaller.');
  return new Promise((resolve,reject)=>{
    const reader=new FileReader();
    reader.onload=()=>resolve({name:file.name,data:reader.result.split(',')[1]});
    reader.onerror=()=>reject(Error('Unable to read this reference.'));
    reader.readAsDataURL(file);
  });
}

function display(result){
  $('origin').textContent=result.source;
  $('explanation').textContent=result.text;
  $('sources').replaceChildren(...result.citations.map(c=>{
    const details=document.createElement('details');
    const title=document.createElement('summary');
    const excerpt=document.createElement('p');
    const location=c.page?'page '+c.page+' · ':'';
    title.textContent='['+c.id+'] '+c.name+' · '+location+'passage '+c.chunk+' · '+c.origin;
    excerpt.textContent=c.excerpt;
    details.append(title,excerpt);
    return details;
  }));
  $('answerPanel').hidden=false;
}

async function search(button,question){
  invalidate();
  const seq=revision;
  const other=$(button==='ask'?'explain':'ask');
  other.disabled=true;
  try{
    await busy($(button),async()=>{
      const payload={design:latest.spec,question};
      const file=$('paper').files[0];
      if(file)payload.attachment=await readFile(file);
      if(revision!==seq)return;
      const result=await request('ask',payload);
      if(revision===seq)display(result);
    });
  }finally{other.disabled=false}
}
$('askForm').onsubmit=e=>{
  e.preventDefault();
  const q=$('question').value.trim();
  if(q)search('ask',q);
};
$('explain').onclick=()=>search('explain','');
